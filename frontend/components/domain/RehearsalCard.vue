<script setup lang="ts">
import type { Rehearsal } from '~/types/music'

const props = defineProps<{ rehearsal: Rehearsal; director?: boolean; busy?: boolean }>()
const emit = defineEmits<{ toggle: []; 'roll-call': [] }>()
const { t } = useI18n()

const date = computed(() => parseIso(props.rehearsal.rehearsal_date))
const weekday = computed(() => longDate(props.rehearsal.rehearsal_date).split(',')[0])
const time = computed(() => hhmm(props.rehearsal.start_time))

const chip = computed(() => (props.director ? directorChip(props.rehearsal) : memberChip(props.rehearsal)))
const button = computed(() => joinButton(props.rehearsal))
const note = computed(() => (props.director ? null : validationNote(props.rehearsal)))
const { me } = useAuth()
</script>

<template>
  <article class="card" :class="{ 'card--past': rehearsal.is_past || rehearsal.cancelled }">
    <div class="date">
      <b>{{ date.day }}</b>
      <span>{{ monthShort(date.monthIndex) }}</span>
      <em>{{ weekday }}</em>
    </div>

    <div class="main">
      <h3>{{ t('music.rehearsal') }}</h3>
      <div class="meta">
        <span><span class="wd">{{ weekday }} · </span>{{ time }}</span>
        <span>{{ rehearsal.location || t('events.placeTbc') }}</span>
      </div>
      <p v-if="note" class="note-italic valnote">{{ t(note) }}</p>
      <div class="who">
        <span class="wl">{{ t('music.signedUp') }}</span>
        <span v-if="!rehearsal.attendees.length" class="none">{{ t('music.nobody') }}</span>
        <span
          v-for="p in rehearsal.attendees"
          :key="p.id"
          class="wn"
          :class="{ 'wn--me': p.id === me?.id }"
        >
          {{ p.first_name }} {{ p.last_name }}<i v-if="p.member_type === 'supporter'" class="pt">{{ t('memberType.supporter') }}</i>
        </span>
      </div>
      <div class="ft">
        <SeatPips :seats="rehearsal.seats" :count="rehearsal.count" :past="rehearsal.is_past" />
        <StatusTag :tone="chip.tone">{{ t(chip.key) }}</StatusTag>
      </div>
    </div>

    <div class="side">
      <SeatPips :seats="rehearsal.seats" :count="rehearsal.count" :past="rehearsal.is_past" />
      <div class="row">
        <span>{{ t('music.ofSeats') }}</span><b>{{ Math.min(rehearsal.count, SEATS_TOTAL) }}</b>
      </div>
      <StatusTag :tone="chip.tone">{{ t(chip.key) }}</StatusTag>
    </div>

    <div v-if="director || !rehearsal.is_past" class="cta">
      <BaseButton v-if="director" variant="ghost" size="sm" @click="emit('roll-call')">
        {{ t(rehearsal.is_past || hasStarted(rehearsal.rehearsal_date) ? 'music.rollCall' : 'music.manage') }}
      </BaseButton>
      <BaseButton
        v-if="!rehearsal.is_past"
        :variant="button.variant"
        :disabled="button.disabled || busy"
        @click="emit('toggle')"
      >
        {{ t(button.key) }}
      </BaseButton>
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
.meta {
  display: flex;
  flex-wrap: wrap;
  gap: 4px 22px;
  margin-top: 8px;
  font-size: 17px;
  color: var(--color-ink-soft);
}
.wd {
  display: none;
}
.valnote {
  margin-top: 8px;
  font-size: 16px;
}
.who {
  margin-top: 12px;
  font-size: 16.5px;
  line-height: 1.6;
}
.wl {
  display: block;
  margin-bottom: 2px;
  font-family: var(--font-title);
  font-size: 11px;
  letter-spacing: 0.2em;
  text-transform: uppercase;
  color: var(--color-crimson-accent);
}
.wn:not(:last-child)::after {
  content: ' · ';
  color: #b9a58e;
}
.wn--me {
  font-weight: 600;
  color: var(--color-crimson);
}
.pt {
  margin-left: 8px;
  font-style: normal;
  font-family: var(--font-title);
  font-size: 10px;
  letter-spacing: 0.14em;
  text-transform: uppercase;
  color: var(--color-crimson-accent);
}
.none {
  font-style: italic;
  color: var(--color-muted);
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
.row {
  display: flex;
  align-items: baseline;
  gap: 8px;
  font-size: 16px;
  color: var(--color-ink-soft);
}
.row b {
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
  gap: 8px;
  padding: 20px 24px 20px 0;
}

@media (max-width: 767px) {
  .card {
    margin-bottom: 12px;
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
  .side {
    display: none;
  }
  .main {
    flex: 1 1 0;
    padding: 12px 14px;
  }
  .main h3 {
    font-size: 16.5px;
    letter-spacing: 0.04em;
  }
  .meta {
    margin-top: 5px;
    font-size: 15px;
  }
  .wd {
    display: inline;
  }
  .who {
    margin-top: 10px;
    font-size: 15.5px;
  }
  .ft {
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 8px;
    margin-top: 10px;
  }
  /* A flat bar across the whole card, like the prototype: no inset, no button border */
  .cta {
    flex-basis: 100%;
    padding: 0;
    gap: 0;
    align-items: stretch;
    border-top: var(--border);
  }
  .cta :deep(.btn) {
    flex: 1 1 0;
    width: auto;
    min-height: 50px;
    border: 0;
  }
  .cta :deep(.btn + .btn) {
    border-left: var(--border);
  }
  .cta :deep(.btn--ghost) {
    background: var(--color-linen-dark);
  }
  .cta :deep(.btn:disabled) {
    background: #e3cfb0;
    color: var(--color-muted);
    opacity: 0.6;
  }
}
</style>
