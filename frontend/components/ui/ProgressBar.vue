<script setup lang="ts">
import { computed } from 'vue'

const props = defineProps<{ value: number; max: number; label: string }>()
const percent = computed(() =>
  props.max > 0 ? Math.min(100, Math.round((props.value / props.max) * 100)) : 0,
)
</script>

<template>
  <div
    class="bar"
    role="progressbar"
    :aria-label="label"
    :aria-valuenow="value"
    aria-valuemin="0"
    :aria-valuemax="max"
  >
    <div class="bar__fill" :style="{ width: `${percent}%` }" />
  </div>
</template>

<style scoped>
.bar {
  height: 8px;
  background: var(--color-line);
}
.bar__fill {
  height: 100%;
  background: linear-gradient(90deg, var(--color-crimson-accent), var(--color-fire));
}
</style>
