<script setup lang="ts">
const props = defineProps<{
  modelValue: boolean
  label: string
  disabled?: boolean
  /** Full-width settings row with a divider (label left, switch right) */
  row?: boolean
}>()
const emit = defineEmits<{ 'update:modelValue': [value: boolean] }>()

function toggle() {
  if (!props.disabled) emit('update:modelValue', !props.modelValue)
}
</script>

<template>
  <button
    class="toggle"
    :class="{ 'toggle--row': row }"
    type="button"
    role="switch"
    :aria-checked="modelValue"
    :disabled="disabled"
    @click="toggle"
  >
    <span class="toggle__label">{{ label }}</span>
    <span class="toggle__track" :class="{ 'toggle__track--on': modelValue }" aria-hidden="true" />
  </button>
</template>

<style scoped>
.toggle {
  display: inline-flex;
  align-items: center;
  gap: 16px;
  min-height: 52px;
  padding: 10px 0;
  background: none;
  border: 0;
  color: var(--color-ink);
  text-align: left;
  cursor: pointer;
}
.toggle--row {
  display: flex;
  width: 100%;
  justify-content: space-between;
  border-bottom: 1px solid var(--color-line);
}
.toggle--row:last-child {
  border-bottom: 0;
}
.toggle:disabled {
  opacity: 0.45;
  cursor: not-allowed;
}
.toggle__track {
  position: relative;
  flex: none;
  width: 44px;
  height: 26px;
  background: var(--color-line);
  border: var(--border);
  transition: 0.2s;
}
.toggle__track::after {
  content: '';
  position: absolute;
  top: 2px;
  left: 2px;
  width: 20px;
  height: 20px;
  background: var(--color-crimson-accent);
  transition: 0.2s;
}
.toggle__track--on {
  background: var(--color-crimson);
}
.toggle__track--on::after {
  left: 20px;
  background: var(--color-fire);
}
</style>
