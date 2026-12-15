<script setup lang="ts">
import type { Rehearsal } from '~/types/music'

// The 8 seats of a day: 3 general, 3 reserved (outlined), 1 supporter (round) and 1 director (square).
const props = defineProps<{ seats: Rehearsal['seats']; count: number; past?: boolean }>()
const { t } = useI18n()

const pips = computed(() =>
  Array.from({ length: SEATS_TOTAL }, (_, i) => {
    if (i < 3) return { on: i < props.seats.general_filled, kind: 'general' }
    if (i < 6) return { on: i - 3 < props.seats.reserved_filled, kind: 'reserved' }
    if (i < 7) return { on: props.seats.supporter_filled > 0, kind: 'supporter' }
    return { on: props.seats.director_filled > 0, kind: 'director' }
  }),
)
</script>

<template>
  <span class="pips" role="img" :aria-label="t('music.seatsLabel', { n: Math.min(count, SEATS_TOTAL) })">
    <i
      v-for="(pip, i) in pips"
      :key="i"
      class="pip"
      :class="[`pip--${pip.kind}`, { 'pip--on': pip.on, 'pip--past': past }]"
    />
  </span>
</template>

<style scoped>
.pips {
  display: flex;
  gap: 11px;
  padding: 2px 4px;
}
.pip {
  width: 12px;
  height: 12px;
  transform: rotate(45deg);
  border: var(--border);
}
.pip--on {
  background: var(--color-fire);
  border-color: var(--color-crimson);
}
.pip--on.pip--past {
  background: #b9a58e;
  border-color: var(--color-muted);
}
.pip--reserved {
  outline: 1px solid var(--color-crimson-accent);
  outline-offset: 3px;
}
.pip--director {
  transform: none;
}
.pip--supporter {
  transform: none;
  border-radius: 50%;
}
@media (max-width: 767px) {
  .pips {
    gap: 10px;
  }
  .pip {
    width: 11px;
    height: 11px;
  }
}
</style>
