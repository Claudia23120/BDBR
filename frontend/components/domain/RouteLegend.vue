<script setup lang="ts">
import type { RoutePoint } from '~/types/route'
import { POINT_KIND_LIST } from '../../utils/route'

const props = defineProps<{ points?: RoutePoint[] }>()
const { t } = useI18n()
const count = (kind: string) => props.points?.filter((p) => p.kind === kind).length
</script>

<template>
  <ul class="legend" :aria-label="t('route.legendHint')">
    <li v-for="kind in POINT_KIND_LIST" :key="kind">
      <RoutePointBadge :kind="kind" />
      <span>{{ t(`route.kind.${kind}`) }}</span>
      <b v-if="count(kind) !== undefined">{{ count(kind) }}</b>
    </li>
  </ul>
</template>

<style scoped>
.legend {
  display: flex;
  flex-wrap: wrap;
  gap: 8px 22px;
  margin: 0;
  padding: 0;
  list-style: none;
}
.legend li {
  display: flex;
  align-items: center;
  gap: 8px;
  color: var(--color-ink);
}
.legend b {
  color: var(--color-crimson-accent);
}
</style>
