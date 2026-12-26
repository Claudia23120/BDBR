<script setup lang="ts">
import type { EventDetail, Person } from '~/types/events'

const { t } = useI18n()
const api = useApi()
const route = useRoute()
const download = useDownload()
const { isAdmin, me } = useAuth()
const files = useFiles()

const id = computed(() => String(route.params.id))
const event = ref<EventDetail | null>(null)
const loading = ref(true)
const notFound = ref(false)
const failed = ref(false)
const confirmDelete = ref(false)

async function load() {
  loading.value = true
  try {
    event.value = await api<EventDetail>(`/events/${id.value}`)
  } catch {
    notFound.value = true
  } finally {
    loading.value = false
  }
}
onMounted(load)
onMounted(() => {
  if (isAdmin.value) files.loadRules()
})

const isMeeting = computed(() => event.value?.kind === 'meeting')
const locked = computed(() => !!event.value && (event.value.is_past || event.value.status === 'cancelled'))

async function run(request: () => Promise<EventDetail | void>) {
  failed.value = false
  try {
    const result = await request()
    if (result) event.value = result
  } catch {
    failed.value = true
  }
}

// Sign-up options (bolos only): "Porto cotxe" and "Vull fer ball parlat"
const brings = ref(false)
const dances = ref(false)
watch(
  event,
  (e) => {
    brings.value = !!e?.me_brings_car
    dances.value = !!e?.me_wants_spoken_dance
  },
  { immediate: true },
)
const sendAttendance = () =>
  run(() =>
    api<EventDetail>(`/events/${id.value}/attendance`, {
      method: 'PUT',
      body: { brings_car: brings.value, wants_spoken_dance: dances.value },
    }),
  )
const toggleAttendance = () =>
  event.value?.me_attending
    ? run(() => api<EventDetail>(`/events/${id.value}/attendance`, { method: 'DELETE' }))
    : sendAttendance()
// Already signed up: changing an option saves it straight away
const setOption = (option: 'brings' | 'dances', value: boolean) => {
  ;(option === 'brings' ? brings : dances).value = value
  if (event.value?.me_attending) sendAttendance()
}
const toggleCancelled = () =>
  run(() =>
    api<EventDetail>(`/events/${id.value}`, {
      method: 'PATCH',
      body: { status: event.value?.status === 'cancelled' ? 'open' : 'cancelled' },
    }),
  )
async function remove() {
  await run(async () => {
    await api(`/events/${id.value}`, { method: 'DELETE' })
    await navigateTo('/bolos')
  })
}
const downloadIcs = () => download(`/events/${id.value}/ics`)

// --- documents ---
const uploading = ref(false)
const uploadFailures = ref<UploadFailure[]>([])
const uploadWarning = computed(() => route.query.files === 'failed')

async function pickFiles(picked: File[]) {
  uploading.value = true
  uploadFailures.value = []
  for (const file of picked) {
    const reason = await files.upload(id.value, file)
    if (reason) uploadFailures.value.push({ name: file.name, reason })
  }
  uploading.value = false
  await load()
}
const removeFile = (fileId: string) =>
  run(async () => {
    await api(`/events/${id.value}/files/${fileId}`, { method: 'DELETE' })
    await load()
  })
const failureText = (f: UploadFailure) => t(`files.error.${f.reason}`, { name: f.name })

// --- admin: correct the attendee list ---
const members = ref<Person[]>([])
const toAdd = ref('')
onMounted(async () => {
  if (isAdmin.value) members.value = await api<Person[]>('/members').catch(() => [])
})
const addable = computed(() =>
  members.value
    .filter((m) => !event.value?.attendees.some((a) => a.id === m.id))
    .map((m) => ({ value: m.id, label: `${m.first_name} ${m.last_name}` })),
)
const addAttendee = () =>
  toAdd.value &&
  run(async () => {
    const result = await api<EventDetail>(`/events/${id.value}/attendees/${toAdd.value}`, { method: 'PUT' })
    toAdd.value = ''
    return result
  })
const removeAttendee = (userId: string) =>
  run(() => api<EventDetail>(`/events/${id.value}/attendees/${userId}`, { method: 'DELETE' }))

// --- presentation ---
const backTo = '/bolos'
const when = computed(() => (event.value ? timeRange(event.value.start_time, event.value.end_time) : ''))
const responsibles = computed(() =>
  event.value?.responsibles.map((r) => `${r.first_name} ${r.last_name}`).join(' · '),
)
const stateLabel = computed(() => {
  if (!event.value) return ''
  if (event.value.status === 'cancelled') return t('events.cancelled')
  if (event.value.is_past) return t('events.past')
  return t(isMeeting.value ? 'events.attendanceOpen' : 'events.signupOpen')
})
const buttonLabel = computed(() => {
  const on = event.value?.me_attending
  if (isMeeting.value) return t(on ? 'events.confirmedCancel' : 'events.confirm')
  return t(on ? 'events.signedUpCancel' : 'events.signUp')
})
</script>

<template>
  <div>
    <template v-if="event">
      <SectionHeader
        :kicker="longDate(event.event_date)"
        :title="event.title"
        :subtitle="t(isMeeting ? 'events.meeting' : 'events.bolo')"
        :back-to="backTo"
        :back-label="t('events.backToList')"
      >
        <template #chips>
          <StatusTag tone="light">{{ t(isMeeting ? 'events.meeting' : 'events.bolo') }}</StatusTag>
          <StatusTag v-if="event.location" tone="light">{{ event.location }}</StatusTag>
          <StatusTag tone="light">{{ stateLabel }}</StatusTag>
        </template>
      </SectionHeader>

      <section class="sec">
        <div class="wrap cols">
          <div class="left">
            <div v-if="isAdmin" class="adm">
              <b>{{ t('events.adminOnly') }}</b>
              <NuxtLink class="adm__btn" :to="`/crea?edit=${event.id}`">{{ t('events.edit') }}</NuxtLink>
              <BaseButton variant="ghost" size="sm" @click="toggleCancelled">
                {{ event.status === 'cancelled' ? t('events.reopen') : t('events.cancel') }}
              </BaseButton>
              <BaseButton variant="ghost" size="sm" @click="confirmDelete = true">
                {{ t('events.delete') }}
              </BaseButton>
            </div>

            <div class="info">
              <template v-if="isMeeting">
                <div>
                  <small>{{ t('events.dateTime') }}</small>
                  {{ dayAndMonth(event.event_date) }}<template v-if="when"> · {{ when }}</template>
                </div>
                <div>
                  <small>{{ t('events.place') }}</small>
                  {{ event.location || t('events.placeTbc') }}
                </div>
              </template>
              <template v-else>
                <div>
                  <small>{{ t('events.call') }}</small>
                  {{ when || t('events.timeTbc') }}
                </div>
                <div>
                  <small>{{ t('events.meetingPoint') }}</small>
                  {{ event.meeting_point || t('events.placeTbc') }}
                </div>
                <div v-if="responsibles" class="info__full">
                  <small>{{ t('events.responsibles') }}</small>
                  {{ responsibles }}
                </div>
              </template>
            </div>

            <div v-if="event.description" class="blk">
              <div class="num">{{ t('events.description') }}</div>
              <p class="prose">{{ event.description }}</p>
            </div>

            <div v-if="event.agenda.length" class="blk">
              <div class="num">{{ t('events.agendaPoints') }}</div>
              <h2 class="title-section">{{ t('events.whatWeDiscuss') }}</h2>
              <ul class="od">
                <li v-for="(point, i) in event.agenda" :key="i">{{ point }}</li>
              </ul>
            </div>

            <div v-if="event.schedule.length" class="blk">
              <div class="num">{{ t('events.schedule') }}</div>
              <h2 class="title-section">{{ t('events.howItGoes') }}</h2>
              <ul class="tl">
                <li v-for="(item, i) in event.schedule" :key="i">
                  <b>{{ hhmm(item.time) }}</b>{{ item.text }}
                </li>
              </ul>
            </div>

            <div v-if="!isMeeting" class="blk">
              <RouteSection :event-id="event.id" />
            </div>

            <div v-if="event.files.length || isAdmin" class="blk">
              <div class="num">{{ t('files.label') }}</div>
              <template v-if="isAdmin">
                <FileDropzone :rules="files.rules.value" @pick="pickFiles" />
                <p v-if="uploading" role="status" class="note-italic">{{ t('files.uploading') }}</p>
                <p v-if="uploadWarning" role="alert" class="note-italic">{{ t('files.someFailed') }}</p>
                <p v-for="f in uploadFailures" :key="f.name" role="alert" class="note-italic">
                  {{ failureText(f) }}
                </p>
              </template>
              <p v-if="!event.files.length" class="note-italic">{{ t('files.none') }}</p>
              <ul class="files">
                <li v-for="f in event.files" :key="f.id">
                  <span class="ic">{{ extLabel(f.filename) }}</span>
                  <span class="nm">
                    <b>{{ f.filename }}</b>
                    <span>
                      {{ formatSize(f.size_bytes) }}
                      <template v-if="f.uploaded_by_name"> · {{ t('files.uploadedBy', { name: f.uploaded_by_name }) }}</template>
                    </span>
                  </span>
                  <BaseButton variant="ghost" size="sm" @click="files.downloadFile(event.id, f.id)">
                    {{ t('files.download') }}
                  </BaseButton>
                  <button
                    v-if="isAdmin"
                    class="frm"
                    type="button"
                    :aria-label="t('files.remove', { name: f.filename })"
                    @click="removeFile(f.id)"
                  >
                    ×
                  </button>
                </li>
              </ul>
            </div>

            <div class="blk">
              <div class="num">{{ t('comments.label') }}</div>
              <EventComments :event-id="event.id" />
            </div>
          </div>

          <aside class="right">
            <BaseCard class="panel signup">
              <div class="num">{{ t(isMeeting ? 'events.attendance' : 'events.signup') }}</div>
              <div class="big">
                {{ event.attendee_count }}
                <small>{{ t(isMeeting ? 'events.confirmedCount' : 'events.signedUpCount') }}</small>
              </div>
              <p v-if="locked || isMeeting" class="hint">
                {{
                  locked
                    ? t(event.status === 'cancelled' ? 'events.lockedCancelled' : 'events.lockedPast')
                    : t('events.confirmHint')
                }}
              </p>
              <div v-else class="gap-btn" />
              <div v-if="!isMeeting" class="options">
                <BaseToggle
                  row
                  :model-value="brings"
                  :label="t('events.bringsCar')"
                  :disabled="locked"
                  @update:model-value="setOption('brings', $event)"
                />
                <BaseToggle
                  row
                  :model-value="dances"
                  :label="t('events.wantsSpokenDance')"
                  :disabled="locked"
                  @update:model-value="setOption('dances', $event)"
                />
              </div>
              <BaseButton
                :variant="event.me_attending ? 'ghost' : 'fire'"
                block
                :disabled="locked"
                @click="toggleAttendance"
              >
                {{ buttonLabel }}
              </BaseButton>
              <p v-if="failed" role="alert" class="err">{{ t('common.error') }}</p>
            </BaseCard>

            <BaseCard class="panel">
              <h3 class="title-s">{{ t('events.whoWillBe') }}</h3>
              <p v-if="!event.attendees.length" class="hint">{{ t('events.nobodyYet') }}</p>
              <ul class="who">
                <li v-for="a in event.attendees" :key="a.id">
                  <UserAvatar :name="`${a.first_name} ${a.last_name}`" size="sm" />
                  <span>
                    {{ a.first_name }} {{ a.last_name }}<template v-if="a.id === me?.id"> {{ t('events.you') }}</template>
                  </span>
                  <em>{{ t(`memberType.${a.member_type}`) }}</em>
                  <span v-if="a.brings_car" class="opt" :title="t('events.bringsCar')">🚗</span>
                  <span v-if="a.wants_spoken_dance" class="opt" :title="t('events.wantsSpokenDance')">💃</span>
                  <button
                    v-if="isAdmin"
                    class="rm"
                    type="button"
                    :aria-label="t('events.removeAttendee', { name: a.first_name })"
                    @click="removeAttendee(a.id)"
                  >
                    ×
                  </button>
                </li>
              </ul>
              <div v-if="isAdmin" class="addrow">
                <BaseSelect
                  id="add-attendee"
                  v-model="toAdd"
                  :label="t('events.addAttendee')"
                  :options="[{ value: '', label: '—' }, ...addable]"
                />
                <BaseButton variant="ghost" size="sm" :disabled="!toAdd" @click="addAttendee">
                  {{ t('events.add') }}
                </BaseButton>
              </div>
            </BaseCard>

            <BaseButton variant="ghost" block class="side-btn" @click="downloadIcs">
              {{ t('events.addToPhone') }}
            </BaseButton>
            <NuxtLink class="side-link" to="/calendari">{{ t('events.seeInCalendar') }}</NuxtLink>
          </aside>
        </div>
      </section>

      <BaseModal
        :open="confirmDelete"
        :title="t('events.deleteTitle')"
        :close-label="t('common.close')"
        @close="confirmDelete = false"
      >
        <p>{{ t('events.deleteText', { title: event.title }) }}</p>
        <p class="modal-actions">
          <BaseButton variant="ghost" @click="confirmDelete = false">{{ t('common.cancel') }}</BaseButton>
          <BaseButton @click="remove">{{ t('events.deleteConfirm') }}</BaseButton>
        </p>
      </BaseModal>
    </template>

    <template v-else>
      <SectionHeader :title="t('events.title')" :back-to="backTo" :back-label="t('events.backToList')" />
      <section class="sec">
        <div class="wrap">
          <p v-if="notFound" role="alert">{{ t('events.notFound') }}</p>
          <EventDetailSkeleton v-else-if="loading" />
        </div>
      </section>
    </template>
  </div>
</template>

<style scoped>
.cols {
  display: flex;
  flex-wrap: wrap;
  gap: 40px;
  align-items: flex-start;
}
.left {
  flex: 999 1 600px;
  min-width: 0;
}
.right {
  flex: 1 1 340px;
  min-width: 0;
}
.blk {
  margin-bottom: 44px;
}
/* The sections without a big title lean on their label, so it is a bit larger */
.blk .num {
  margin-bottom: 18px;
  font-size: 16px;
}
.adm {
  display: flex;
  flex-wrap: wrap;
  gap: 10px 14px;
  align-items: center;
  padding: 12px 16px;
  margin-bottom: 24px;
  border: 1px dashed var(--color-crimson-accent);
  font-size: 15.5px;
  color: var(--color-ink-soft);
}
.adm b {
  font-family: var(--font-title);
  font-size: 11.5px;
  letter-spacing: 0.2em;
  text-transform: uppercase;
  color: var(--color-crimson-accent);
}
.adm__btn {
  display: inline-flex;
  align-items: center;
  min-height: 40px;
  padding: 8px 14px;
  border: var(--border);
  color: var(--color-crimson);
  font-family: var(--font-title);
  font-size: 11.5px;
  letter-spacing: 0.14em;
  text-transform: uppercase;
  text-decoration: none;
}
.info {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  border-top: var(--border);
  border-left: var(--border);
  margin-bottom: 44px;
}
.info div {
  padding: 16px 18px;
  border-right: var(--border);
  border-bottom: var(--border);
  background: var(--color-card);
}
.info small {
  display: block;
  margin-bottom: 4px;
  font-family: var(--font-title);
  font-size: 11px;
  letter-spacing: 0.22em;
  text-transform: uppercase;
  color: var(--color-crimson-accent);
}
.info__full {
  grid-column: 1 / -1;
}
.prose {
  white-space: pre-line;
}
.od li {
  position: relative;
  padding: 0 0 14px 28px;
}
.od li::before {
  content: '';
  position: absolute;
  left: 4px;
  top: 9px;
  width: 10px;
  height: 10px;
  transform: rotate(45deg);
  background: var(--color-fire);
  border: 1px solid var(--color-crimson);
}
.tl {
  border-left: var(--border);
  margin-left: 8px;
}
.tl li {
  position: relative;
  padding: 0 0 22px 28px;
}
.tl li::before {
  content: '';
  position: absolute;
  left: -6px;
  top: 8px;
  width: 11px;
  height: 11px;
  transform: rotate(45deg);
  background: var(--color-fire);
  border: 1px solid var(--color-crimson);
}
.tl b {
  margin-right: 14px;
  font-family: var(--font-title);
  font-weight: 600;
  font-size: 20px;
  letter-spacing: 0.06em;
  color: var(--color-crimson);
}
.files li {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 10px 16px;
  padding: 14px 16px;
  margin-bottom: 10px;
  background: var(--color-card);
  border: 1px solid var(--color-ochre-dark);
}
.files .ic {
  flex: none;
  width: 38px;
  height: 44px;
  display: grid;
  place-items: center;
  font-family: var(--font-title);
  font-size: 10px;
  letter-spacing: 0.06em;
  color: var(--color-crimson);
  background: var(--color-linen-dark);
  border: var(--border);
}
.files .nm {
  flex: 1 1 200px;
  min-width: 0;
}
.files .nm b {
  display: block;
  font-weight: 600;
  word-break: break-word;
}
.files .nm span {
  font-size: 14.5px;
  color: var(--color-muted);
}
.frm {
  flex: none;
  width: 40px;
  height: 40px;
  border: var(--border);
  background: transparent;
  color: var(--color-crimson-accent);
  font-size: 20px;
  cursor: pointer;
}
.panel .num {
  margin-bottom: 10px;
}
.big {
  font-family: var(--font-title);
  font-size: 48px;
  line-height: 1;
  color: var(--color-crimson);
}
.big small {
  font-size: 20px;
  letter-spacing: 0.06em;
  color: var(--color-crimson-accent);
}
.hint {
  margin: 10px 0 18px;
  font-style: italic;
  color: var(--color-ink-soft);
}
.gap-btn {
  height: 18px;
}
.options {
  margin-bottom: 14px;
  border-top: 1px solid var(--color-line);
}
.opt {
  flex: none;
  font-size: 16px;
}
.err {
  margin-top: 8px;
  color: #a3410a;
}
.who li {
  display: flex;
  align-items: center;
  gap: 14px;
  padding: 6px 0;
  border-bottom: 1px solid var(--color-line);
}
.who li:last-child {
  border-bottom: 0;
}
.who em {
  margin-left: auto;
  font-style: normal;
  font-size: 14px;
  color: var(--color-crimson-accent);
}
.rm {
  flex: none;
  width: 36px;
  height: 36px;
  border: 0;
  background: transparent;
  color: var(--color-crimson-accent);
  font-size: 20px;
  cursor: pointer;
}
.addrow {
  display: flex;
  gap: 10px;
  align-items: flex-end;
  margin-top: 18px;
}
.addrow :deep(.field) {
  flex: 1;
}
.side-btn {
  margin-bottom: 12px;
}
.side-link {
  display: flex;
  align-items: center;
  justify-content: center;
  min-height: var(--tap-size);
  border: var(--border);
  color: var(--color-crimson);
  font-family: var(--font-title);
  font-size: 13px;
  letter-spacing: 0.14em;
  text-transform: uppercase;
  text-decoration: none;
}
.modal-actions {
  display: flex;
  gap: 12px;
  justify-content: flex-end;
  margin-top: 20px;
}
@media (max-width: 767px) {
  .blk .num {
    margin-bottom: 12px;
    font-size: 13.5px;
  }
  .cols {
    gap: 0;
  }
  /* On mobile the sign-up panel comes first (like the prototype), the rest follows the content */
  .right {
    display: contents;
  }
  .right > *,
  .left {
    flex: 0 0 100%;
  }
  .signup {
    order: -1;
  }
  .info {
    margin-bottom: 22px;
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
  .info div {
    padding: 12px 14px;
  }
  .blk {
    margin-bottom: 22px;
  }
  .big {
    font-size: 40px;
  }
}
</style>
