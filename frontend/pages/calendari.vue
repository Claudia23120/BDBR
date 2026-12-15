<script setup lang="ts">
import type { EventSummary } from '~/types/events'
import type { Rehearsal } from '~/types/music'
import { eventPath } from '~/types/events'

const { t } = useI18n()
const api = useApi()
const download = useDownload()

const now = new Date()
const year = ref(now.getFullYear())
const month = ref(now.getMonth())
interface Birthday {
  id: string
  first_name: string
  last_name: string
  date: string
}

const events = ref<EventSummary[]>([])
const birthdays = ref<Birthday[]>([])
const rehearsals = ref<Rehearsal[]>([])
const failed = ref(false)

const today = todayIso()
const grid = computed(() => monthGrid(year.value, month.value))
const range = computed(() => monthRange(year.value, month.value))
const title = computed(() => `${capitalizeFirst(monthName(month.value))} ${year.value}`)
const capitalizeFirst = (text: string) => text.charAt(0).toUpperCase() + text.slice(1)

async function load() {
  failed.value = false
  try {
    const query = { date_from: range.value.from, date_to: range.value.to }
    ;[events.value, birthdays.value, rehearsals.value] = await Promise.all([
      api<EventSummary[]>('/events', { query }),
      api<Birthday[]>('/birthdays', { query }),
      api<Rehearsal[]>('/rehearsals', { query: { ...query, when: 'all' } }),
    ])
  } catch {
    failed.value = true
  }
}
watch([year, month], load)
onMounted(load)

function go(step: number) {
  const next = new Date(year.value, month.value + step, 1)
  year.value = next.getFullYear()
  month.value = next.getMonth()
}

const byDay = computed(() => {
  const map = new Map<string, EventSummary[]>()
  for (const event of events.value) {
    map.set(event.event_date, [...(map.get(event.event_date) ?? []), event])
  }
  return map
})
const birthdaysByDay = computed(() => {
  const map = new Map<string, Birthday[]>()
  for (const b of birthdays.value) map.set(b.date, [...(map.get(b.date) ?? []), b])
  return map
})
const evs = (iso: string) => byDay.value.get(iso) ?? []
const bdays = (iso: string) => birthdaysByDay.value.get(iso) ?? []
const rehearsalsOn = (iso: string) => rehearsals.value.filter((r) => r.rehearsal_date === iso)
const birthdayChip = (b: Birthday) => shortName(b.first_name, b.last_name)

// Events and birthdays in one date-ordered list for the sidebar agenda
const agenda = computed(() =>
  [
    ...events.value.map((e) => ({
      key: e.id,
      date: e.event_date,
      title: e.title,
      detail: detail(e),
      to: eventPath(e),
    })),
    ...rehearsals.value.map((r) => ({
      key: `r-${r.id}`,
      date: r.rehearsal_date,
      title: t('music.rehearsal'),
      detail: `${t('calendar.rehearsal')} · ${hhmm(r.start_time)}`,
      to: '/assajos',
    })),
    ...birthdays.value.map((b) => ({
      key: `b-${b.id}`,
      date: b.date,
      title: t('calendar.birthdayOf', { name: deName(`${b.first_name} ${b.last_name}`) }),
      detail: t('calendar.birthday'),
      to: '',
    })),
  ].sort((a, b) => a.date.localeCompare(b.date)),
)
const chipLabel = (e: EventSummary) => `${hhmm(e.start_time)} ${e.title}`.trim()
const detail = (e: EventSummary) =>
  `${t(e.kind === 'bolo' ? 'events.bolo' : 'events.meeting')} · ${timeRange(e.start_time, e.end_time) || t('events.timeTbc')}`

const exportMonth = () =>
  download('/calendar.ics', {
    date_from: range.value.from,
    date_to: range.value.to,
    birthdays: 'true',
  })
</script>

<template>
  <div>
    <SectionHeader
      :kicker="t('calendar.kicker')"
      :title="t('calendar.title')"
      :mobile-title="t('calendar.mobileTitle')"
      :subtitle="t('calendar.mobileSubtitle')"
      :lead="t('calendar.lead')"
      image="/img/bg-head.jpg"
    />
    <section class="sec">
      <div class="wrap cols">
        <div class="cal">
          <div class="mh">
            <h2>{{ title }}</h2>
            <div class="arrows">
              <button class="arr" type="button" :aria-label="t('calendar.prev')" @click="go(-1)">‹</button>
              <button class="arr" type="button" :aria-label="t('calendar.next')" @click="go(1)">›</button>
            </div>
          </div>
          <p v-if="failed" role="alert">{{ t('common.error') }}</p>

          <div class="scroll">
            <div class="g">
              <div class="dow">
                <div v-for="d in ['Dl', 'Dt', 'Dc', 'Dj', 'Dv', 'Ds', 'Dg']" :key="d">{{ d }}</div>
              </div>
              <div class="days">
                <div
                  v-for="cell in grid"
                  :key="cell.iso"
                  class="day"
                  :class="{ out: !cell.inMonth, hoy: cell.iso === today }"
                >
                  <span class="dn">{{ cell.day }}</span>
                  <template v-if="cell.inMonth">
                    <NuxtLink
                      v-for="e in evs(cell.iso)"
                      :key="e.id"
                      class="ev"
                      :class="e.kind === 'bolo' ? 'ev--bolo' : 'ev--meeting'"
                      :to="eventPath(e)"
                    >
                      {{ chipLabel(e) }}
                    </NuxtLink>
                    <NuxtLink v-for="r in rehearsalsOn(cell.iso)" :key="r.id" class="ev ev--rehearsal" to="/assajos">
                      {{ hhmm(r.start_time) }} {{ t('calendar.rehearsal') }}
                    </NuxtLink>
                    <span v-for="b in bdays(cell.iso)" :key="b.id" class="ev ev--birthday">
                      {{ birthdayChip(b) }}
                    </span>
                    <span class="dots" aria-hidden="true">
                      <i v-for="e in evs(cell.iso)" :key="e.id" class="dt" :class="e.kind === 'bolo' ? 'dt--bolo' : 'dt--meeting'" />
                      <i v-for="r in rehearsalsOn(cell.iso)" :key="r.id" class="dt" />
                      <i v-for="b in bdays(cell.iso)" :key="b.id" class="dt dt--birthday" />
                    </span>
                  </template>
                </div>
              </div>
            </div>
          </div>

          <div class="legend">
            <span><i class="sw sw--bolo" />{{ t('events.bolo') }}</span>
            <span><i class="sw" />{{ t('calendar.rehearsal') }}</span>
            <span><i class="sw sw--meeting" />{{ t('events.meeting') }}</span>
            <span><i class="sw sw--birthday" />{{ t('calendar.birthday') }}</span>
          </div>
        </div>

        <aside class="sidebar">
          <BaseCard>
            <div class="num">{{ t('calendar.thisMonth') }}</div>
            <h3 class="title-s">{{ t('calendar.agenda') }}</h3>
            <p v-if="!agenda.length" class="note">{{ t('calendar.empty') }}</p>
            <ul class="agenda">
              <li v-for="item in agenda" :key="item.key">
                <span class="d"><b>{{ parseIso(item.date).day }}</b><span>{{ weekdayShort(item.date) }}</span></span>
                <span>
                  <NuxtLink v-if="item.to" :to="item.to">{{ item.title }}</NuxtLink>
                  <strong v-else>{{ item.title }}</strong>
                  <small>{{ item.detail }}</small>
                </span>
              </li>
            </ul>
          </BaseCard>
          <BaseButton variant="ghost" block class="gap" @click="exportMonth">{{ t('calendar.addMonth') }}</BaseButton>
          <NuxtLink class="all" to="/bolos">{{ t('calendar.seeAll') }}</NuxtLink>
        </aside>
      </div>
    </section>
  </div>
</template>

<style scoped>
.cols {
  display: flex;
  flex-wrap: wrap;
  gap: 36px;
  align-items: flex-start;
}
.cal {
  flex: 999 1 640px;
  min-width: 0;
}
.sidebar {
  flex: 1 1 300px;
  min-width: 0;
}
.mh {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  margin-bottom: 18px;
}
.mh h2 {
  font-size: clamp(26px, 3vw, 38px);
  letter-spacing: 0.04em;
  color: var(--color-crimson);
}
.arrows {
  display: flex;
  gap: 8px;
}
.arr {
  width: 44px;
  height: 44px;
  border: var(--border);
  background: transparent;
  color: var(--color-crimson);
  font-family: var(--font-title);
  font-size: 20px;
  cursor: pointer;
}
.arr:hover {
  background: var(--color-linen-dark);
}
.scroll {
  overflow-x: auto;
}
.g {
  min-width: 660px;
}
.dow,
.days {
  display: grid;
  grid-template-columns: repeat(7, minmax(0, 1fr));
}
.dow {
  background: var(--color-crimson);
  color: var(--color-ochre);
}
.dow div {
  padding: 10px 8px;
  text-align: center;
  font-family: var(--font-title);
  font-size: 12px;
  letter-spacing: 0.2em;
  text-transform: uppercase;
}
.days {
  border-left: 1px solid var(--color-ochre-dark);
  border-top: 1px solid var(--color-ochre-dark);
}
.day {
  min-height: 112px;
  padding: 8px;
  display: flex;
  flex-direction: column;
  gap: 5px;
  background: var(--color-card);
  border-right: 1px solid var(--color-ochre-dark);
  border-bottom: 1px solid var(--color-ochre-dark);
}
.day.out {
  background: #efe2cc;
}
.day.out .dn {
  opacity: 0.4;
}
.day.hoy {
  outline: 2px solid var(--color-fire);
  outline-offset: -2px;
}
.dn {
  font-family: var(--font-title);
  font-size: 15px;
  color: var(--color-crimson);
}
.ev {
  display: block;
  padding: 4px 6px;
  font-size: 13.5px;
  line-height: 1.2;
  text-decoration: none;
  border-left: 3px solid var(--color-crimson-accent);
}
.ev--bolo {
  background: var(--color-crimson);
  color: var(--color-ochre);
  border-color: var(--color-fire);
}
.ev--bolo:hover {
  background: var(--color-crimson-accent);
}
.ev--meeting {
  background: var(--color-linen);
  color: var(--color-ink);
  border-color: var(--color-ochre-dark);
  border-left-style: dashed;
}
.ev--rehearsal {
  background: var(--color-linen-dark);
  color: var(--color-ink);
}
.ev--rehearsal:hover {
  background: var(--color-line);
}
.ev--birthday {
  background: var(--color-ochre);
  color: var(--color-ink);
  border-color: var(--color-fire);
}
.dots {
  display: none;
}
.legend {
  display: flex;
  flex-wrap: wrap;
  gap: 8px 22px;
  margin-top: 18px;
  font-size: 15px;
}
.legend span {
  display: inline-flex;
  align-items: center;
  gap: 8px;
}
.sw {
  display: inline-block;
  width: 16px;
  height: 12px;
  border-left: 3px solid var(--color-crimson-accent);
  background: var(--color-linen-dark);
}
.sw--bolo {
  background: var(--color-crimson);
  border-color: var(--color-fire);
}
.sw--birthday {
  background: var(--color-ochre);
  border-color: var(--color-fire);
}
.sw--meeting {
  background: var(--color-linen);
  border-color: var(--color-ochre-dark);
}
.agenda li {
  display: flex;
  gap: 14px;
  align-items: flex-start;
  padding: 12px 0;
  border-bottom: 1px solid var(--color-line);
}
.agenda li:last-child {
  border-bottom: 0;
}
.agenda .d {
  flex: none;
  width: 52px;
  text-align: center;
  font-family: var(--font-title);
  line-height: 1;
  color: var(--color-crimson);
}
.agenda .d b {
  display: block;
  font-weight: 500;
  font-size: 28px;
}
.agenda .d span {
  font-size: 11px;
  letter-spacing: 0.2em;
  text-transform: uppercase;
  color: var(--color-crimson-accent);
}
.agenda a,
.agenda strong {
  font-weight: 600;
  text-decoration: none;
}
.agenda a:hover {
  text-decoration: underline;
}
.agenda small {
  display: block;
  font-size: 15px;
  color: var(--color-muted);
}
.note {
  font-style: italic;
}
.gap {
  margin-top: 18px;
}
.all {
  display: flex;
  align-items: center;
  justify-content: center;
  min-height: var(--tap-size);
  margin-top: 12px;
  border: 1px solid var(--color-fire);
  background: var(--color-crimson);
  color: var(--color-ochre);
  font-family: var(--font-title);
  font-size: 13px;
  letter-spacing: 0.14em;
  text-transform: uppercase;
  text-decoration: none;
}

/* Mobile: compact month with dots, agenda below */
@media (max-width: 767px) {
  .cols {
    gap: 16px;
  }
  .cal,
  .sidebar {
    flex-basis: 100%;
  }
  .g {
    min-width: 0;
  }
  .mh h2 {
    font-size: 23px;
  }
  .dow div {
    padding: 8px 0;
    font-size: 11px;
    letter-spacing: 0.12em;
  }
  .day {
    min-height: 0;
    height: 50px;
    padding: 4px 2px;
    align-items: center;
    gap: 4px;
  }
  .dn {
    font-size: 14px;
    line-height: 1.2;
  }
  .ev {
    display: none;
  }
  .dots {
    display: flex;
    gap: 3px;
    justify-content: center;
  }
  .dt {
    width: 8px;
    height: 8px;
    transform: rotate(45deg);
    background: var(--color-ochre-dark);
    border: 1px solid var(--color-crimson-accent);
  }
  .dt--bolo {
    background: var(--color-fire);
    border-color: var(--color-crimson);
  }
  .dt--meeting {
    background: var(--color-linen);
  }
  .dt--birthday {
    background: var(--color-ochre);
    border-color: var(--color-fire);
    border-radius: 50%;
    transform: none;
  }
  .all {
    display: none;
  }
}
</style>
