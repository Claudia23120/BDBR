<script setup lang="ts">
const props = defineProps<{ rules: FileRules | null }>()
const emit = defineEmits<{ pick: [files: File[]] }>()
const { t } = useI18n()

function onChange(event: Event) {
  const input = event.target as HTMLInputElement
  const files = Array.from(input.files ?? [])
  input.value = '' // allows picking the same file again
  if (files.length) emit('pick', files)
}
</script>

<template>
  <label class="drop">
    <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 16V4M7 9l5-5 5 5M4 16v4h16v-4" /></svg>
    <b>{{ t('files.upload') }}</b>
    <span>{{ rules ? t('files.hint', { size: rules.max_size_mb }) : t('files.hintShort') }}</span>
    <input
      class="visually-hidden"
      type="file"
      multiple
      :accept="rules ? acceptAttr(rules) : undefined"
      @change="onChange"
    />
  </label>
</template>

<style scoped>
.drop {
  position: relative;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 6px;
  padding: 26px;
  margin-bottom: 18px;
  text-align: center;
  border: 1px dashed var(--color-crimson-accent);
  background: var(--color-linen-dark);
  cursor: pointer;
}
.drop:hover,
.drop:focus-within {
  background: var(--color-line);
}
.drop svg {
  width: 30px;
  height: 30px;
  stroke: var(--color-crimson);
  fill: none;
  stroke-width: 1.4;
}
.drop b {
  font-family: var(--font-title);
  font-weight: 500;
  letter-spacing: 0.1em;
  color: var(--color-crimson);
}
.drop span {
  font-size: 15px;
  color: var(--color-muted);
}
</style>
