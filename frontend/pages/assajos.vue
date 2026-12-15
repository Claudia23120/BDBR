<script setup lang="ts">
import type { Rehearsal } from '~/types/music'

const { t } = useI18n()
const api = useApi()
const { me, isAdmin } = useAuth()

const isDirector = computed(() => !!me.value?.is_music_director)
// The junta sees the attendance counters; only directors see (and set) "bon nivell"
const canSeeMembers = computed(() => isDirector.value || isAdmin.value)

const view = ref<'rehearsals' | 'members'>('rehearsals')
const when = ref<'upcoming' | 'past'>('upcoming')
const rehearsals = ref<Rehearsal[]>([])
const loading = ref(true)
const failed = ref(false)
const busyId = ref('')
const joinError = ref('')
const rollCallId = ref<string | null>(null)

const creating = ref(false)
const form = reactive({ rehearsal_date: '', start_time: '20:30', location: '' })
const createError = ref('')

const viewTabs = computed(() => [
  { key: 'rehearsals', label: t('music.rehearsals') },
  { key: 'members', label: t('music.membersTab') },
])
const whenTabs = computed(() => [
  { key: 'upcoming', label: t('events.upcoming') },
  { key: 'past', label: t('events.pastTab') },
])

async function load() {
  loading.value = true
  failed.value = false
  try {
    rehearsals.value = await api<Rehearsal[]>('/rehearsals', { query: { when: when.value } })
  } catch {
    failed.value = true
  } finally {
    loading.value = false
  }
}
watch(when, load)
onMounted(load)

async function toggle(r: Rehearsal) {
  busyId.value = r.id
  joinError.value = ''
  try {
    const updated = await api<Rehearsal>(`/rehearsals/${r.id}/signup`, {
      method: r.me.state === 'going' ? 'DELETE' : 'PUT',
    })
    Object.assign(r, updated)
  } catch (e: any) {
    // Someone may have taken the last seat meanwhile: show the fresh state
    joinError.value = t('music.error.taken')
    await load()
  } finally {
    busyId.value = ''
  }
}

async function create() {
  createError.value = ''
  if (!form.rehearsal_date) {
    createError.value = t('music.error.date')
    return
  }
  try {
    await api('/rehearsals', { method: 'POST', body: { ...form } })
    Object.assign(form, { rehearsal_date: '', start_time: '20:30', location: '' })
    creating.value = false
    when.value = 'upcoming'
    await load()
  } catch {
    createError.value = t('common.error')
  }
}

const kicker = computed(() => t(isDirector.value ? 'music.kickerDirector' : 'music.kicker'))
const lead = computed(() => t(isDirector.value ? 'music.leadDirector' : 'music.lead'))
</script>

<template>
  <div>
    <SectionHeader :kicker="kicker" :title="t('music.title')" :subtitle="t('music.kicker')" :lead="lead">
      <template #action>
        <button
          v-if="isDirector && view === 'rehearsals'"
          class="plus"
          type="button"
          :aria-label="t('music.create')"
          @click="creating = !creating"
        >
          {{ creating ? '×' : '+' }}
        </button>
      </template>
    </SectionHeader>

    <section class="sec">
      <div class="wrap">
        <BaseTabs v-if="canSeeMembers" v-model="view" class="views" :items="viewTabs" :label="t('music.title')" />

        <template v-if="view === 'rehearsals'">
          <div class="note" :class="{ 'note--member': !isDirector }">
            <svg viewBox="0 0 24 24" aria-hidden="true">
              <template v-if="isDirector"><path d="M12 3l8 3v6c0 4.5-3.4 8-8 9-4.6-1-8-4.5-8-9V6l8-3z" /><path d="M9 12l2 2 4-4" /></template>
              <template v-else><circle cx="12" cy="12" r="9" /><path d="M12 7v5l3 2" /></template>
            </svg>
            <div v-if="isDirector">
              <b>{{ t('music.directorNote') }}</b> {{ t('music.directorNoteText') }}
            </div>
            <div v-else class="member-note">{{ t('music.memberNote') }}</div>
          </div>

          <div class="num">{{ t('music.agenda') }}</div>
          <h2 class="title-section">{{ t('music.days') }}</h2>

          <div class="toolbar">
            <BaseTabs v-model="when" :items="whenTabs" :label="t('events.filterLabel')" />
            <BaseButton v-if="isDirector" class="create-btn" @click="creating = !creating">
              {{ creating ? t('groups.closeNew') : t('music.create') }}
            </BaseButton>
          </div>

          <BaseCard v-if="creating && isDirector">
            <h3 class="title-s">{{ t('music.newRehearsal') }}</h3>
            <form @submit.prevent="create">
              <div class="grid2">
                <FormField id="r-date" v-model="form.rehearsal_date" type="date" :label="t('create.date')" required />
                <FormField id="r-time" v-model="form.start_time" type="time" :label="t('music.time')" required />
                <div class="full">
                  <FormField id="r-place" v-model="form.location" :label="t('create.place')" :placeholder="t('music.placePlaceholder')" />
                </div>
              </div>
              <p class="note-italic">{{ t('music.sevenSeats') }}</p>
              <div class="actions">
                <BaseButton type="submit">{{ t('music.createSubmit') }}</BaseButton>
                <span v-if="createError" role="alert" class="note-italic">{{ createError }}</span>
              </div>
            </form>
          </BaseCard>

          <p v-if="joinError" role="alert" class="alert">{{ joinError }}</p>
          <p v-if="failed" role="alert">{{ t('common.error') }}</p>
          <template v-else-if="loading">
            <EventCardSkeleton v-for="n in 3" :key="n" />
          </template>
          <p v-else-if="!rehearsals.length" class="empty">{{ t('music.empty') }}</p>
          <RehearsalCard
            v-for="r in rehearsals"
            :key="r.id"
            :rehearsal="r"
            :director="isDirector"
            :busy="busyId === r.id"
            @toggle="toggle(r)"
            @roll-call="rollCallId = r.id"
          />
        </template>

        <MusicMembersPanel v-else :director="isDirector" />
      </div>
    </section>

    <RollCallModal :rehearsal-id="rollCallId" @close="rollCallId = null" @changed="load" />
  </div>
</template>

<style scoped>
.views {
  margin-bottom: 28px;
}
.note {
  display: flex;
  gap: 12px;
  align-items: flex-start;
  padding: 14px 18px;
  margin-bottom: 26px;
  background: var(--color-card);
  border: 1px solid var(--color-ochre-dark);
}
.note svg {
  flex: none;
  width: 22px;
  height: 22px;
  margin-top: 2px;
  stroke: var(--color-crimson-accent);
  fill: none;
  stroke-width: 1.5;
}
.toolbar {
  display: flex;
  flex-wrap: wrap;
  gap: 12px 16px;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 26px;
}
.grid2 {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 0 18px;
}
.full {
  grid-column: 1 / -1;
}
.actions {
  display: flex;
  flex-wrap: wrap;
  gap: 12px;
  align-items: center;
  margin-top: 16px;
}
.alert {
  margin-bottom: 14px;
  color: #a3410a;
}
.empty {
  padding: 40px;
  text-align: center;
  font-style: italic;
  border: 1px dashed var(--color-crimson-accent);
  color: var(--color-ink-soft);
}
.plus {
  width: 44px;
  height: 44px;
  display: grid;
  place-items: center;
  background: var(--color-crimson);
  border: 1px solid var(--color-fire);
  color: var(--color-ochre);
  font-family: var(--font-title);
  font-size: 26px;
  cursor: pointer;
}
@media (min-width: 768px) {
  .note--member {
    display: none;
  }
}
@media (max-width: 767px) {
  .create-btn {
    display: none;
  }
  .views {
    margin-bottom: 16px;
  }
  .note {
    padding: 12px 14px;
    margin-bottom: 16px;
    font-size: 15.5px;
  }
  .toolbar {
    margin-bottom: 14px;
  }
  .grid2 {
    grid-template-columns: minmax(0, 1fr);
  }
}
</style>
