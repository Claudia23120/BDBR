<script setup lang="ts">
import type { PointKind, RoutePoint } from '~/types/route'
import { POINT_KIND_LIST } from '../../utils/route'

// Edits one important point: its kind and its optional name. Only the editor uses it.
const props = defineProps<{ point: RoutePoint; index: number }>()
const emit = defineEmits<{
  update: [patch: Partial<Pick<RoutePoint, 'kind' | 'name'>>]
  remove: []
  close: []
}>()
const { t } = useI18n()
const kinds = computed(() => POINT_KIND_LIST.map((k) => ({ value: k, label: t(`route.kind.${k}`) })))
</script>

<template>
  <div class="form">
    <div class="form__head">
      <RoutePointBadge :kind="point.kind" />
      <b>{{ t('route.editor.pointN', { n: index + 1 }) }}</b>
    </div>
    <BaseSelect
      :id="`point-kind-${index}`"
      :model-value="point.kind"
      :label="t('route.editor.pointKind')"
      :options="kinds"
      @update:model-value="emit('update', { kind: $event as PointKind })"
    />
    <FormField
      :id="`point-name-${index}`"
      :model-value="point.name"
      :label="t('route.editor.pointName')"
      @update:model-value="emit('update', { name: $event })"
    />
    <div class="form__actions">
      <BaseButton variant="ghost" size="sm" @click="emit('remove')">{{ t('events.delete') }}</BaseButton>
      <BaseButton variant="ghost" size="sm" @click="emit('close')">{{ t('common.close') }}</BaseButton>
    </div>
  </div>
</template>

<style scoped>
.form {
  display: grid;
  gap: 10px;
  padding: 14px;
  background: var(--color-card);
  border: var(--border);
}
.form__head {
  display: flex;
  align-items: center;
  gap: 10px;
}
.form__actions {
  display: flex;
  gap: 10px;
}
</style>
