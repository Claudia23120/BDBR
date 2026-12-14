<script setup lang="ts">
import type { EventDetail, EventKind, Person } from '~/types/events'
import { eventPath } from '~/types/events'

const { t } = useI18n()
const api = useApi()
const route = useRoute()
const { isAdmin } = useAuth()
const fileTools = useFiles()
const queued = ref<File[]>([])
const queueErrors = ref<string[]>([])

// Only the junta creates or edits; the API enforces it too.
if (!isAdmin.value) await navigateTo('/bolos')

const editId = computed(() => (route.query.edit ? String(route.query.edit) : ''))
const kind = ref<EventKind>('bolo')
const form = reactive({
  title: '',
  event_date: '',
  location: '',
  description: '',
  meeting_point: '',
  start_time: '',
  end_time: '',
  agenda: '',
})
const responsibleIds = ref<string[]>([])
const schedule = ref<{ time: string; text: string }[]>([{ time: '', text: '' }])
const coords = ref<{ lat: number; lng: number } | null>(null)
const search = ref('')
const searchState = ref<'idle' | 'notFound' | 'error'>('idle')
const notify = ref(true)
const busy = ref(false)
const failed = ref(false)

const titulars = ref<Person[]>([])
const pickResponsible = ref('')

onMounted(async () => {
  fileTools.loadRules()
  titulars.value = await api<Person[]>('/members', { query: { member_type: 'titular' } }).catch(() => [])
  if (!editId.value) return
  const event = await api<EventDetail>(`/events/${editId.value}`).catch(() => null)
  if (!event) return navigateTo('/bolos')
  kind.value = event.kind
  Object.assign(form, {
    title: event.title,
    event_date: event.event_date,
    location: event.location,
    description: event.description,
    meeting_point: event.meeting_point ?? '',
    start_time: hhmm(event.start_time),
    end_time: hhmm(event.end_time),
    agenda: event.agenda.join('\n'),
  })
  responsibleIds.value = event.responsibles.map((r) => r.id)
  schedule.value = event.schedule.length
    ? event.schedule.map((s) => ({ time: hhmm(s.time), text: s.text }))
    : [{ time: '', text: '' }]
  if (event.latitude != null && event.longitude != null)
    coords.value = { lat: event.latitude, lng: event.longitude }
})

const isBolo = computed(() => kind.value === 'bolo')
const kindTabs = computed(() => [
  { key: 'bolo', label: t('create.bolo') },
  { key: 'meeting', label: t('create.meeting') },
])
const name = (p: Person) => `${p.first_name} ${p.last_name}`
const chosen = computed(() =>
  responsibleIds.value.map((id) => titulars.value.find((p) => p.id === id)).filter(Boolean) as Person[],
)
const pickable = computed(() => [
  { value: '', label: '—' },
  ...titulars.value
    .filter((p) => !responsibleIds.value.includes(p.id))
    .map((p) => ({ value: p.id, label: name(p) })),
])
function addResponsible() {
  if (pickResponsible.value) responsibleIds.value.push(pickResponsible.value)
  pickResponsible.value = ''
}

async function findPlace() {
  searchState.value = 'idle'
  if (!search.value.trim()) return
  try {
    const found = await $fetch<{ lat: string; lon: string }[]>(
      'https://nominatim.openstreetmap.org/search',
      { query: { format: 'json', limit: 1, q: search.value, 'accept-language': 'ca' } },
    )
    if (!found.length) searchState.value = 'notFound'
    else coords.value = { lat: Number(found[0].lat), lng: Number(found[0].lon) }
  } catch {
    searchState.value = 'error'
  }
}

const preview = computed(() => {
  const date = form.event_date ? parseIso(form.event_date) : null
  const time = isBolo.value ? form.start_time : form.start_time
  return {
    day: date ? date.day : '—',
    month: date ? monthShort(date.monthIndex) : '',
    title: form.title || t(isBolo.value ? 'create.previewBolo' : 'create.previewMeeting'),
    line: `${time || t('events.timeTbc')} · ${form.location || t('events.placeTbc')}`,
  }
})

function queueFiles(picked: File[]) {
  queueErrors.value = []
  for (const file of picked) {
    const problem = fileTools.rules.value ? fileProblem(file, fileTools.rules.value) : null
    if (problem) queueErrors.value.push(t(`files.error.${problem}`, { name: file.name }))
    else queued.value.push(file)
  }
}

async function submit() {
  busy.value = true
  failed.value = false
  const body = {
    title: form.title,
    description: form.description,
    location: form.location,
    latitude: coords.value?.lat ?? null,
    longitude: coords.value?.lng ?? null,
    event_date: form.event_date,
    start_time: form.start_time || null,
    end_time: form.end_time || null,
    meeting_point: isBolo.value ? form.meeting_point || null : null,
    agenda: isBolo.value ? null : form.agenda || null,
    responsible_ids: isBolo.value ? responsibleIds.value : [],
    schedule: isBolo.value ? schedule.value.filter((s) => s.time && s.text.trim()) : [],
  }
  try {
    const saved = editId.value
      ? await api<EventDetail>(`/events/${editId.value}`, { method: 'PATCH', body })
      : await api<EventDetail>('/events', { method: 'POST', body: { ...body, kind: kind.value, notify: notify.value } })
    // The event exists now, so the files can be uploaded against its id
    let someFailed = false
    for (const file of queued.value) {
      if (await fileTools.upload(saved.id, file)) someFailed = true
    }
    await navigateTo({ path: eventPath(saved), query: someFailed ? { files: 'failed' } : {} })
  } catch {
    failed.value = true
  } finally {
    busy.value = false
  }
}
</script>

<template>
  <div>
    <SectionHeader
      :kicker="t('create.kicker')"
      :title="editId ? t('create.titleEdit') : t('create.title')"
      :lead="t('create.lead')"
      :subtitle="t('create.kicker')"
      back-to="/bolos"
      :back-label="t('events.backToList')"
    />
    <section class="sec">
      <div class="wrap">
        <template v-if="!editId">
          <div class="num">{{ t('create.whatToCreate') }}</div>
          <h2 class="title-section">{{ t('create.kindTitle') }}</h2>
          <BaseTabs v-model="kind" class="kinds" :items="kindTabs" :label="t('create.kindTitle')" />
        </template>

        <form class="cols" @submit.prevent="submit">
          <div class="fm">
            <BaseCard>
              <div class="num">{{ t('create.data') }}</div>
              <h3 class="title-s">{{ t('create.general') }}</h3>
              <div class="grid2">
                <div class="full">
                  <FormField id="title" v-model="form.title" :label="t('create.titleField')" :placeholder="t('create.titlePlaceholder')" required />
                </div>
                <FormField id="date" v-model="form.event_date" type="date" :label="t('create.date')" required />
                <FormField id="location" v-model="form.location" :label="t('create.place')" :placeholder="t('create.placePlaceholder')" />
                <div class="full">
                  <FormField id="description" v-model="form.description" multiline :label="t('create.description')" :placeholder="t('create.descriptionPlaceholder')" />
                </div>
              </div>
            </BaseCard>

            <template v-if="isBolo">
              <BaseCard>
                <div class="num">{{ t('create.bolo') }}</div>
                <h3 class="title-s">{{ t('create.callTitle') }}</h3>
                <div class="grid2">
                  <div class="full">
                    <FormField id="point" v-model="form.meeting_point" :label="t('events.meetingPoint')" :placeholder="t('create.pointPlaceholder')" />
                  </div>
                  <FormField id="from" v-model="form.start_time" type="time" :label="t('create.callFrom')" />
                  <FormField id="until" v-model="form.end_time" type="time" :label="t('create.callUntil')" />
                </div>
              </BaseCard>

              <BaseCard>
                <div class="num">{{ t('create.bolo') }}</div>
                <h3 class="title-s">{{ t('events.responsibles') }}</h3>
                <p class="note-italic hint">{{ t('create.responsiblesHint') }}</p>
                <div class="tags">
                  <span v-for="p in chosen" :key="p.id" class="tag">
                    {{ name(p) }}
                    <button type="button" :aria-label="t('create.remove')" @click="responsibleIds = responsibleIds.filter((id) => id !== p.id)">×</button>
                  </span>
                </div>
                <div class="row2">
                  <BaseSelect id="responsible" v-model="pickResponsible" :label="t('create.addResponsible')" :options="pickable" />
                  <BaseButton variant="ghost" :disabled="!pickResponsible" @click="addResponsible">{{ t('events.add') }}</BaseButton>
                </div>
              </BaseCard>

              <BaseCard>
                <div class="num">{{ t('create.bolo') }}</div>
                <h3 class="title-s">{{ t('create.scheduleTitle') }}</h3>
                <div v-for="(row, i) in schedule" :key="i" class="hr">
                  <input v-model="row.time" class="inp" type="time" :aria-label="t('create.time')" />
                  <input v-model="row.text" class="inp" type="text" :aria-label="t('create.whatHappens')" :placeholder="t('create.whatPlaceholder')" />
                  <button type="button" :aria-label="t('create.removePoint')" @click="schedule.splice(i, 1)">×</button>
                </div>
                <BaseButton variant="ghost" size="sm" @click="schedule.push({ time: '', text: '' })">{{ t('create.addPoint') }}</BaseButton>
              </BaseCard>

              <BaseCard>
                <div class="num">{{ t('create.bolo') }}</div>
                <h3 class="title-s">{{ t('events.map') }}</h3>
                <div class="searchrow">
                  <FormField id="search" v-model="search" :label="t('create.searchPlace')" :placeholder="t('create.searchPlaceholder')" />
                  <BaseButton variant="ghost" @click="findPlace">{{ t('create.search') }}</BaseButton>
                </div>
                <p v-if="searchState === 'notFound'" role="alert" class="note-italic">{{ t('create.notFound') }}</p>
                <p v-if="searchState === 'error'" role="alert" class="note-italic">{{ t('create.searchError') }}</p>
                <div v-if="coords" class="mapbox">
                  <EventMap :lat="coords.lat" :lng="coords.lng" :label="t('events.mapLabel', { place: search || form.location })" />
                </div>
                <p v-if="coords" class="mapnote">
                  <BaseButton variant="ghost" size="sm" @click="coords = null">{{ t('create.removeMap') }}</BaseButton>
                </p>
                <p v-else class="note-italic">{{ t('create.noMap') }}</p>
              </BaseCard>
            </template>

            <BaseCard v-if="!isBolo">
              <div class="num">{{ t('create.meeting') }}</div>
              <h3 class="title-s">{{ t('create.meetingTitle') }}</h3>
              <div class="grid2">
                <FormField id="start" v-model="form.start_time" type="time" :label="t('create.startTime')" />
                <FormField id="end" v-model="form.end_time" type="time" :label="t('create.endTime')" />
                <div class="full">
                  <FormField id="agenda" v-model="form.agenda" multiline :label="t('create.agenda')" :placeholder="t('create.agendaPlaceholder')" />
                </div>
              </div>
            </BaseCard>

            <BaseCard>
              <div class="num">{{ t('files.label') }}</div>
              <h3 class="title-s">{{ t('files.title') }}</h3>
              <FileDropzone :rules="fileTools.rules.value" @pick="queueFiles" />
              <p v-for="e in queueErrors" :key="e" role="alert" class="note-italic">{{ e }}</p>
              <p v-if="!queued.length" class="note-italic">{{ t('files.queueEmpty') }}</p>
              <ul class="queue">
                <li v-for="(file, i) in queued" :key="file.name + i">
                  <span class="qic">{{ extLabel(file.name) }}</span>
                  <span class="qnm"><b>{{ file.name }}</b><br /><small>{{ formatSize(file.size) }}</small></span>
                  <button type="button" :aria-label="t('files.removeFromQueue', { name: file.name })" @click="queued.splice(i, 1)">×</button>
                </li>
              </ul>
            </BaseCard>
          </div>

          <aside class="sm2">
            <div class="pv">
              <div class="pv__date"><b>{{ preview.day }}</b><span>{{ preview.month }}</span></div>
              <div class="pv__text">
                <h3>{{ preview.title }}</h3>
                <p>{{ preview.line }}</p>
              </div>
            </div>
            <template v-if="!editId">
              <BaseToggle v-model="notify" row :label="t('create.notify')" />
              <p class="note-italic hint">{{ notify ? t('create.notifyOn') : t('create.notifyOff') }}</p>
            </template>
            <BaseButton type="submit" block :disabled="busy">
              {{ editId ? t('create.saveChanges') : t(isBolo ? 'create.createBolo' : 'create.createMeeting') }}
            </BaseButton>
            <p v-if="failed" role="alert" class="note-italic">{{ t('common.error') }}</p>
            <NuxtLink class="cancel" :to="editId ? eventPath({ id: editId, kind }) : '/bolos'">{{ t('common.cancel') }}</NuxtLink>
          </aside>
        </form>
      </div>
    </section>
  </div>
</template>

<style scoped>
.kinds {
  margin-bottom: 32px;
}
.cols {
  display: flex;
  flex-wrap: wrap;
  gap: 36px;
  align-items: flex-start;
}
.fm {
  flex: 999 1 600px;
  min-width: 0;
}
.sm2 {
  flex: 1 1 320px;
  min-width: 0;
  position: sticky;
  top: 90px;
}
.grid2 {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 0 18px;
}
.full {
  grid-column: 1 / -1;
}
.hint {
  margin: 4px 0 14px;
}
.tags {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin: 10px 0 14px;
}
.tag {
  display: inline-flex;
  align-items: center;
  gap: 10px;
  padding: 6px 6px 6px 14px;
  border: 1px solid var(--color-ochre-dark);
  background: var(--color-linen);
}
.tag button {
  width: 32px;
  height: 32px;
  border: 0;
  background: transparent;
  color: var(--color-crimson-accent);
  font-size: 20px;
  cursor: pointer;
}
.row2,
.searchrow {
  display: flex;
  gap: 10px;
  align-items: flex-end;
}
.row2 :deep(.field),
.searchrow :deep(.field) {
  flex: 1;
}
.searchrow :deep(.field) {
  margin-bottom: 0;
}
.hr {
  display: grid;
  grid-template-columns: 130px minmax(0, 1fr) 44px;
  gap: 10px;
  margin-bottom: 10px;
  align-items: center;
}
.inp {
  width: 100%;
  min-height: var(--tap-size);
  padding: 9px 12px;
  border: var(--border);
  background: var(--color-card);
  color: var(--color-ink);
  font-size: 18px;
}
.hr button {
  width: 44px;
  height: 44px;
  border: var(--border);
  background: transparent;
  color: var(--color-crimson-accent);
  font-size: 20px;
  cursor: pointer;
}
.mapbox {
  margin-top: 14px;
  border: var(--border);
}
.mapnote {
  margin-top: 10px;
}
.queue li {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 10px 14px;
  margin-bottom: 8px;
  background: var(--color-linen);
  border: 1px solid var(--color-ochre-dark);
}
.qic {
  flex: none;
  width: 38px;
  height: 44px;
  display: grid;
  place-items: center;
  font-family: var(--font-title);
  font-size: 10px;
  color: var(--color-crimson);
  background: var(--color-linen-dark);
  border: var(--border);
}
.qnm {
  flex: 1;
  min-width: 0;
  word-break: break-word;
}
.qnm small {
  font-size: 14.5px;
  color: var(--color-muted);
}
.queue button {
  width: 44px;
  height: 44px;
  border: var(--border);
  background: transparent;
  color: var(--color-crimson-accent);
  font-size: 20px;
  cursor: pointer;
}
.pv {
  display: flex;
  margin-bottom: 18px;
  background: var(--color-card);
  border: var(--border);
}
.pv__date {
  flex: 0 0 84px;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 14px 6px;
  text-align: center;
  background: var(--color-crimson);
  color: var(--color-ochre);
}
.pv__date b {
  font-family: var(--font-title);
  font-weight: 500;
  font-size: 34px;
  line-height: 1;
}
.pv__date span {
  margin-top: 4px;
  font-family: var(--font-title);
  font-size: 11px;
  letter-spacing: 0.26em;
  text-transform: uppercase;
  color: var(--color-ochre-dark);
}
.pv__text {
  min-width: 0;
  padding: 14px 16px;
}
.pv h3 {
  font-weight: 600;
  font-size: 19px;
  letter-spacing: 0.04em;
  line-height: 1.2;
  color: var(--color-crimson);
}
.pv p {
  margin-top: 6px;
  font-size: 16px;
  color: var(--color-ink-soft);
}
.cancel {
  display: flex;
  align-items: center;
  justify-content: center;
  min-height: var(--tap-size);
  margin-top: 12px;
  border: var(--border);
  color: var(--color-crimson);
  font-family: var(--font-title);
  font-size: 13px;
  letter-spacing: 0.14em;
  text-transform: uppercase;
  text-decoration: none;
}
@media (max-width: 767px) {
  .cols {
    gap: 16px;
  }
  .sm2 {
    position: static;
    flex-basis: 100%;
  }
  .grid2 {
    grid-template-columns: minmax(0, 1fr);
  }
  .hr {
    grid-template-columns: 110px minmax(0, 1fr) 44px;
  }
}
</style>
