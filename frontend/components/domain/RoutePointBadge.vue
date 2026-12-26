<script setup lang="ts">
import type { PointKind } from '~/types/route'
import { POINT_KINDS } from '../../utils/route'

// The icon of a kind of important point: the same one on the map, the legend and the lists
withDefaults(defineProps<{ kind: PointKind; size?: number }>(), { size: 22 })
</script>

<template>
  <span
    class="badge"
    :class="{ 'badge--round': POINT_KINDS[kind].round }"
    :style="{ background: POINT_KINDS[kind].color, width: `${size}px`, height: `${size}px`, fontSize: `${size * 0.6}px` }"
    aria-hidden="true"
  >
    {{ POINT_KINDS[kind].glyph }}
  </span>
</template>

<style scoped>
.badge {
  display: inline-flex;
  flex: none;
  align-items: center;
  justify-content: center;
  color: #fff;
  border: 2px solid #fff;
  border-radius: 4px;
  box-shadow: 0 1px 4px rgb(0 0 0 / 0.45);
  line-height: 1;
}
.badge--round {
  border-radius: 50%;
}
</style>
