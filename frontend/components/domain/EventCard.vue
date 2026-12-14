<script setup lang="ts">
import type { EventSummary } from '~/types/events'
import { eventPath } from '~/types/events'

const props = defineProps<{ event: EventSummary }>()
const { t } = useI18n()

const date = computed(() => parseIso(props.event.event_date))
const when = computed(
  () => timeRange(props.event.start_time, props.event.end_time) || t('events.timeTbc'),
)
const place = computed(() => props.event.location || t('events.placeTbc'))
const isMeeting = computed(() => props.event.kind === 'meeting')

const state = computed<{ label: string; tone: 'default' | 'ok' | 'muted' | 'alert' }>(() => {
  if (props.event.status === 'cancelled') return { label: t('events.cancelled'), tone: 'alert' }
  if (props.event.is_past) return { label: t('events.past'), tone: 'muted' }
  if (props.event.me_attending)
    return { label: t(isMeeting.value ? 'events.youWillBe' : 'events.youGo'), tone: 'ok' }
  return { label: t('events.open'), tone: 'default' }
})
</script>

<template>
  <article class="card" :class="{ 'card--past': event.is_past || event.status === 'cancelled' }">
    <div class="date">
      <b>{{ date.day }}</b>
      <span>{{ monthShort(date.monthIndex) }}</span>
      <em>{{ date.year }}</em>
    </div>
    <div class="main">
      <h3>
        <NuxtLink :to="eventPath(event)">{{ event.title }}</NuxtLink>
      </h3>
      <div class="meta">
        <span>
          <svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="9" /><path d="M12 7v5l3 2" /></svg>
          {{ when }}
        </span>
        <span>
          <svg viewBox="0 0 24 24" aria-hidden="true">
            <path d="M12 21s7-6.2 7-11.5A7 7 0 0 0 5 9.5C5 14.8 12 21 12 21z" /><circle cx="12" cy="9.5" r="2.5" />
          </svg>
          {{ place }}
        </span>
      </div>
      <p v-if="event.description" class="desc">{{ event.description }}</p>
      <div class="ft">
        <span>
          <b>{{ event.attendee_count }}</b>
          {{ t(isMeeting ? 'events.confirmedCount' : 'events.signedUpCount') }}
        </span>
        <StatusTag :tone="state.tone">{{ state.label }}</StatusTag>
      </div>
    </div>
    <div class="side">
      <div class="count">
        <b>{{ event.attendee_count }}</b>
        <span>{{ t(isMeeting ? 'events.confirmedCount' : 'events.signedUpCount') }}</span>
      </div>
      <StatusTag :tone="state.tone">{{ state.label }}</StatusTag>
    </div>
    <div class="cta">
      <NuxtLink class="open" :to="eventPath(event)">{{ t('events.open_') }}</NuxtLink>
    </div>
  </article>
</template>

<style scoped>
.card {
  display: flex;
  flex-wrap: wrap;
  align-items: stretch;
  margin-bottom: 16px;
  background: var(--color-card);
  border: var(--border);
}
.date {
  flex: 0 0 110px;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 16px 10px;
  text-align: center;
  background: var(--color-crimson);
  color: var(--color-ochre);
}
.card--past .date {
  background: var(--color-muted);
}
.date b {
  font-family: var(--font-title);
  font-weight: 500;
  font-size: 44px;
  line-height: 1;
}
.date span {
  margin-top: 6px;
  font-family: var(--font-title);
  font-size: 12px;
  letter-spacing: 0.28em;
  text-transform: uppercase;
  color: var(--color-ochre-dark);
}
.date em {
  margin-top: 4px;
  font-style: normal;
  font-size: 13px;
  opacity: 0.75;
}
.main {
  flex: 999 1 280px;
  min-width: 0;
  padding: 20px 24px;
}
.main h3 {
  font-weight: 600;
  font-size: 22px;
  letter-spacing: 0.05em;
  line-height: 1.2;
  color: var(--color-crimson);
}
.main h3 a {
  text-decoration: none;
}
.main h3 a:hover {
  text-decoration: underline;
}
.meta {
  display: flex;
  flex-wrap: wrap;
  gap: 4px 22px;
  margin-top: 8px;
  font-size: 17px;
  color: var(--color-ink-soft);
}
.meta span {
  display: inline-flex;
  align-items: center;
  gap: 8px;
}
.meta svg {
  flex: none;
  width: 16px;
  height: 16px;
  stroke: var(--color-crimson-accent);
  fill: none;
  stroke-width: 1.5;
}
.desc {
  margin-top: 10px;
  font-style: italic;
  color: var(--color-ink-soft);
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
}
.ft {
  display: none;
}
.side {
  flex: 0 0 200px;
  display: flex;
  flex-direction: column;
  justify-content: center;
  align-items: flex-start;
  gap: 8px;
  padding: 20px 24px;
  border-left: 1px solid var(--color-line);
}
.count {
  display: flex;
  align-items: baseline;
  gap: 8px;
  font-size: 16px;
  color: var(--color-ink-soft);
}
.count b {
  order: -1;
  font-family: var(--font-title);
  font-weight: 500;
  font-size: 34px;
  line-height: 1;
  color: var(--color-crimson);
}
.cta {
  flex: 0 0 auto;
  display: flex;
  align-items: center;
  padding: 20px 24px 20px 0;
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
.open:hover {
  background: var(--color-linen-dark);
}

/* Mobile: compact card, the whole card reads as one block */
@media (max-width: 767px) {
  .card {
    margin-bottom: 12px;
    flex-wrap: nowrap;
  }
  .date {
    flex: 0 0 70px;
    padding: 10px 4px;
  }
  .date b {
    font-size: 30px;
  }
  .date span {
    font-size: 11px;
    letter-spacing: 0.24em;
  }
  .date em,
  .desc,
  .cta {
    display: none;
  }
  .main {
    flex: 1;
    padding: 12px 14px 4px;
  }
  .main h3 {
    font-size: 16.5px;
    letter-spacing: 0.04em;
  }
  .meta {
    display: block;
    margin-top: 5px;
    font-size: 15px;
  }
  .meta svg {
    display: none;
  }
  .meta span + span::before {
    content: ' · ';
  }
  .side {
    display: none;
  }
  .ft {
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 8px;
    margin: 10px 0 8px;
    font-size: 15px;
  }
  .ft b {
    font-family: var(--font-title);
    font-weight: 500;
    font-size: 18px;
    color: var(--color-crimson);
  }
}
</style>
