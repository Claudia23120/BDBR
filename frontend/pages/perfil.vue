<script setup lang="ts">
import type { Me } from '~/composables/useAuth'
import type { EventSummary } from '~/types/events'
import { eventPath } from '~/types/events'
import type { MyStats } from '~/types/music'

const { t } = useI18n()
const api = useApi()
const { me, signOut } = useAuth()

const form = reactive({
  first_name: me.value?.first_name ?? '',
  last_name: me.value?.last_name ?? '',
  phone: me.value?.phone ?? '',
  dni: me.value?.dni ?? '',
  birth_date: me.value?.birth_date ?? '',
  joined_at: me.value?.joined_at ?? '',
  emergency_contact_name: me.value?.emergency_contact_name ?? '',
  emergency_contact_phone: me.value?.emergency_contact_phone ?? '',
})
const status = ref<'idle' | 'saved' | 'error'>('idle')

// Attendance panels and next bolos (the same numbers the junta can't alter by hand)
const stats = ref<MyStats | null>(null)
const upcoming = ref<EventSummary[]>([])
onMounted(async () => {
  stats.value = await api<MyStats>('/me/stats').catch(() => null)
  const bolos = await api<EventSummary[]>('/events', { query: { kind: 'bolo', when: 'upcoming' } }).catch(() => [])
  upcoming.value = bolos.filter((b) => b.me_attending && b.status === 'open').slice(0, 5)
})
const boloPercent = computed(() =>
  stats.value && stats.value.bolos_total > 0
    ? Math.round((stats.value.bolos_attended / stats.value.bolos_total) * 100)
    : null,
)
const minimumDone = computed(() => !!stats.value && stats.value.rehearsals_missing === 0)
const dniError = computed(() =>
  form.dni.trim() && !isValidDni(form.dni) ? t('profile.dniInvalid') : undefined,
)

const fullName = computed(() => `${me.value?.first_name ?? ''} ${me.value?.last_name ?? ''}`.trim())
const sinceYear = computed(() => me.value?.joined_at?.slice(0, 4))

async function patch(body: Record<string, unknown>) {
  try {
    me.value = await api<Me>('/me', { method: 'PATCH', body })
    status.value = 'saved'
  } catch {
    status.value = 'error'
  }
}

const save = () => {
  if (dniError.value) return
  return patch({
    ...form,
    // Empty optional fields are stored as null
    phone: form.phone || null,
    dni: form.dni.trim() ? cleanDni(form.dni) : null,
    birth_date: form.birth_date || null,
    joined_at: form.joined_at || null,
    emergency_contact_name: form.emergency_contact_name || null,
    emergency_contact_phone: form.emergency_contact_phone || null,
  })
}

const notifications = [
  { key: 'notify_bolos', label: 'profile.notifyBolos' },
  { key: 'notify_meetings', label: 'profile.notifyMeetings' },
  { key: 'notify_rehearsals', label: 'profile.notifyRehearsals' },
] as const
const pushPrefs = [
  { key: 'push_bolos', label: 'profile.pushBolos' },
  { key: 'push_meetings', label: 'profile.pushMeetings' },
  { key: 'push_rehearsals', label: 'profile.pushRehearsals' },
] as const

const push = usePush()
const pushFailed = ref(false)
onMounted(push.refresh)
async function togglePush(on: boolean) {
  pushFailed.value = false
  try {
    await (on ? push.enable() : push.disable())
  } catch {
    pushFailed.value = true
  }
}

async function logout() {
  await signOut()
  await navigateTo('/login')
}
</script>

<template>
  <div v-if="me">
    <SectionHeader
      :kicker="t('profile.kicker')"
      :title="t('profile.title')"
      :subtitle="t('app.tagline')"
      :lead="t('profile.lead')"
    />
    <section class="sec">
      <div class="wrap cols">
        <div class="left">
          <div class="id">
            <UserAvatar :name="fullName" size="lg" />
            <h2>{{ fullName }}</h2>
            <StatusTag tone="ok">{{ t(`memberType.${me.member_type}`) }}</StatusTag>
            <p v-if="sinceYear" class="since">{{ t('profile.since', { year: sinceYear }) }}</p>
          </div>
          <BaseCard v-if="stats" class="st st-bolos">
            <div class="num">{{ t('profile.yearLabel', { year: stats.year }) }}</div>
            <h3 class="title-s">{{ t('profile.boloAttendance') }}</h3>
            <div class="bigrow">
              <span class="big">{{ boloPercent === null ? '—' : `${boloPercent}%` }}</span>
              <i18n-t v-if="boloPercent !== null" keypath="profile.boloAttendanceText" tag="span" class="bigtext">
                <template #done><b>{{ stats.bolos_attended }}</b></template>
                <template #total><b>{{ stats.bolos_total }}</b></template>
              </i18n-t>
              <span v-else class="bigtext">{{ t('profile.noBolosYet') }}</span>
            </div>
            <ProgressBar :value="stats.bolos_attended" :max="Math.max(stats.bolos_total, 1)" :label="t('profile.boloAttendance')" class="pb" />
            <p class="note-italic small">{{ t('profile.countedFromJanuary') }}</p>
          </BaseCard>

          <BaseCard v-if="stats" class="st st-reh">
            <div class="num">{{ t('profile.yearLabel', { year: stats.year }) }}</div>
            <h3 class="title-s">{{ t('profile.rehearsalAttendance') }}</h3>
            <div class="bigrow">
              <span class="big">{{ stats.rehearsals_attended }}</span>
              <i18n-t keypath="profile.rehearsalsDone" tag="span" class="bigtext">
                <template #min><b>{{ stats.rehearsals_minimum }}</b></template>
              </i18n-t>
            </div>
            <ProgressBar
              :value="Math.min(stats.rehearsals_attended, stats.rehearsals_minimum)"
              :max="stats.rehearsals_minimum"
              :label="t('profile.rehearsalAttendance')"
              class="pb"
            />
            <p class="status"><StatusTag :tone="minimumDone ? 'ok' : 'default'">{{ t(minimumDone ? 'profile.minimumDone' : 'profile.belowMinimum') }}</StatusTag></p>
            <p class="note-italic small">
              {{ minimumDone ? t('profile.minimumDoneText', { min: stats.rehearsals_minimum }) : t('profile.minimumMissing', { n: stats.rehearsals_missing }) }}
            </p>
          </BaseCard>

          <BaseButton variant="ghost" block class="logout" @click="logout">{{ t('profile.logout') }}</BaseButton>
        </div>

        <div class="right">
          <BaseCard>
            <div class="num">{{ t('profile.personal') }}</div>
            <h3 class="title-s">{{ t('profile.details') }}</h3>
            <form @submit.prevent="save">
              <div class="grid2">
                <FormField id="first_name" v-model="form.first_name" :label="t('profile.firstName')" required />
                <FormField id="last_name" v-model="form.last_name" :label="t('profile.lastName')" required />
                <FormField
                  id="dni"
                  v-model="form.dni"
                  :label="t('profile.dni')"
                  :placeholder="t('profile.dniPlaceholder')"
                  :error="dniError"
                />
                <FormField id="birth_date" v-model="form.birth_date" type="date" :label="t('profile.birthDate')" />
                <FormField
                  id="phone"
                  v-model="form.phone"
                  type="tel"
                  :label="t('profile.phone')"
                  :placeholder="t('profile.phonePlaceholder')"
                />
                <FormField
                  id="email"
                  :model-value="me.email"
                  type="email"
                  :label="t('profile.email')"
                  :hint="t('profile.emailHint')"
                  disabled
                />
                <FormField
                  id="joined_at"
                  v-model="form.joined_at"
                  type="date"
                  :label="t('profile.joinedAt')"
                />
              </div>
              <BaseToggle
                :model-value="me.show_birthday"
                :label="t('profile.showBirthday')"
                @update:model-value="patch({ show_birthday: $event })"
              />
              <p class="note-italic hint">{{ t('profile.showBirthdayHint') }}</p>
              <h4 class="sub-title">{{ t('profile.emergency') }}</h4>
              <div class="grid2">
                <FormField
                  id="ec_name"
                  v-model="form.emergency_contact_name"
                  :label="t('profile.emergencyName')"
                  :placeholder="t('profile.namePlaceholder')"
                />
                <FormField
                  id="ec_phone"
                  v-model="form.emergency_contact_phone"
                  type="tel"
                  :label="t('profile.phone')"
                  :placeholder="t('profile.phonePlaceholder')"
                />
              </div>
              <div class="save">
                <BaseButton type="submit">{{ t('profile.save') }}</BaseButton>
                <span v-if="status === 'saved'" class="note-italic" role="status">{{ t('profile.saved') }}</span>
                <span v-if="status === 'error'" class="note-italic" role="alert">{{ t('common.error') }}</span>
              </div>
            </form>
          </BaseCard>

          <BaseCard class="upcoming">
            <div class="num">{{ t('profile.upcomingKicker') }}</div>
            <h3 class="title-s">{{ t('profile.upcomingTitle') }}</h3>
            <p v-if="!upcoming.length" class="note-italic">{{ t('profile.noUpcoming') }}</p>
            <ul class="mine">
              <li v-for="b in upcoming" :key="b.id">
                <span class="d">
                  <b>{{ parseIso(b.event_date).day }}</b><span>{{ monthShort(parseIso(b.event_date).monthIndex) }}</span>
                </span>
                <NuxtLink class="t" :to="eventPath(b)">
                  {{ b.title }}
                  <small>{{ [hhmm(b.start_time), b.location].filter(Boolean).join(' · ') }}</small>
                </NuxtLink>
                <NuxtLink class="open" :to="eventPath(b)">{{ t('events.open_') }}</NuxtLink>
              </li>
            </ul>
          </BaseCard>

          <BaseCard class="alerts">
            <div class="num">{{ t('profile.alerts') }}</div>
            <h3 class="title-s">{{ t('profile.notifications') }}</h3>

            <h4 class="sub">{{ t('profile.byEmail') }}</h4>
            <BaseToggle
              v-for="n in notifications"
              :key="n.key"
              row
              :model-value="me[n.key]"
              :label="t(n.label)"
              @update:model-value="patch({ [n.key]: $event })"
            />

            <template v-if="push.state.value !== 'unavailable' && push.state.value !== 'checking'">
              <h4 class="sub">{{ t('profile.byDevice') }}</h4>
              <template v-if="push.state.value === 'on' || push.state.value === 'off'">
                <BaseToggle
                  row
                  :model-value="push.state.value === 'on'"
                  :disabled="push.busy.value"
                  :label="t('push.toggle')"
                  @update:model-value="togglePush"
                />
                <p v-if="pushFailed" role="alert" class="note-italic">{{ t('push.failed') }}</p>
                <p v-else class="note-italic push-hint">{{ t('push.hint') }}</p>
                <BaseToggle
                  v-for="n in pushPrefs"
                  :key="n.key"
                  row
                  :model-value="push.state.value === 'on' && me[n.key]"
                  :disabled="push.state.value !== 'on'"
                  :label="t(n.label)"
                  @update:model-value="patch({ [n.key]: $event })"
                />
              </template>
              <p v-else class="note-italic">{{ t(`push.${push.state.value}`) }}</p>
            </template>
          </BaseCard>
        </div>
      </div>
    </section>
  </div>
</template>

<style scoped>
.sub {
  margin: 22px 0 2px;
  font-family: var(--font-title);
  font-size: 11.5px;
  font-weight: 500;
  letter-spacing: 0.2em;
  text-transform: uppercase;
  color: var(--color-crimson-accent);
}
.sub:first-of-type {
  margin-top: 14px;
}
.push-hint {
  margin: 8px 0 4px;
}
.cols {
  display: flex;
  flex-wrap: wrap;
  gap: 36px;
  align-items: flex-start;
}
.left {
  flex: 1 1 300px;
  min-width: 0;
}
.right {
  flex: 999 1 560px;
  min-width: 0;
}
.id {
  display: flex;
  flex-direction: column;
  align-items: center;
  text-align: center;
  gap: 8px;
  padding: 32px 26px;
  margin-bottom: 24px;
  background: var(--color-card);
  border: var(--border);
}
.id h2 {
  font-size: 26px;
  letter-spacing: 0.05em;
  color: var(--color-crimson);
}
.since {
  font-style: italic;
  color: var(--color-ink-soft);
}
.bigrow {
  display: flex;
  align-items: baseline;
  gap: 12px;
}
.big {
  font-family: var(--font-title);
  font-size: 56px;
  line-height: 1;
  color: var(--color-crimson);
}
.bigtext {
  color: var(--color-ink-soft);
}
.pb {
  margin-top: 14px;
}
.status {
  margin-top: 12px;
}
.small {
  margin-top: 10px;
  font-size: 15px;
}
.mine li {
  display: flex;
  flex-wrap: wrap;
  gap: 6px 16px;
  align-items: center;
  padding: 14px 0;
  border-bottom: 1px solid var(--color-line);
}
.mine li:last-child {
  border-bottom: 0;
}
.mine .d {
  flex: none;
  width: 58px;
  height: 58px;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  background: var(--color-crimson);
  color: var(--color-ochre);
  font-family: var(--font-title);
  line-height: 1;
}
.mine .d b {
  font-weight: 500;
  font-size: 24px;
}
.mine .d span {
  margin-top: 3px;
  font-size: 10.5px;
  letter-spacing: 0.2em;
  text-transform: uppercase;
  color: var(--color-ochre-dark);
}
.mine .t {
  flex: 1 1 200px;
  font-weight: 600;
  text-decoration: none;
}
.mine .t:hover {
  text-decoration: underline;
}
.mine small {
  display: block;
  font-weight: 400;
  font-size: 15px;
  color: var(--color-muted);
}
.open {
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
.hint {
  font-size: 15px;
}
.grid2 {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 0 18px;
}
.save {
  display: flex;
  flex-wrap: wrap;
  gap: 14px;
  align-items: center;
  margin-top: 22px;
}
@media (max-width: 767px) {
  .cols {
    /* every block already carries its own bottom margin */
    gap: 0;
  }
  .id {
    padding: 22px 18px;
    margin-bottom: 16px;
  }
  .grid2 {
    grid-template-columns: minmax(0, 1fr);
  }
  /* Identity card first, then the forms, "Surt" last (as in the prototype) */
  .left,
  .right {
    display: contents;
  }
  .id,
  .left > .st,
  .right > *,
  .logout {
    flex: 0 0 100%;
  }
  .id {
    order: -4;
  }
  .st-bolos {
    order: -3;
  }
  .st-reh {
    order: -2;
  }
  .upcoming {
    order: -1;
  }
  .alerts {
    order: 1;
  }
  .logout {
    order: 2;
  }
  .big {
    font-size: 44px;
  }
}
</style>
