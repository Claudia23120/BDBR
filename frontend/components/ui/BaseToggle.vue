<script setup lang="ts">
const props = defineProps<{ modelValue: boolean; label: string; disabled?: boolean }>()
const emit = defineEmits<{ 'update:modelValue': [value: boolean] }>()

function toggle() {
  if (!props.disabled) emit('update:modelValue', !props.modelValue)
}
</script>

<template>
  <button
    class="toggle"
    type="button"
    role="switch"
    :aria-checked="modelValue"
    :disabled="disabled"
    @click="toggle"
  >
    <span class="toggle__track" :class="{ 'toggle__track--on': modelValue }" aria-hidden="true">
      <span class="toggle__thumb" />
    </span>
    <span class="toggle__label">{{ label }}</span>
  </button>
</template>

<style scoped>
.toggle {
  display: inline-flex;
  align-items: center;
  gap: var(--space-2);
  min-height: var(--tap-size);
  padding: 0;
  background: none;
  border: 0;
  font: inherit;
  color: var(--color-ink);
  cursor: pointer;
}
.toggle:disabled {
  opacity: 0.45;
  cursor: not-allowed;
}
.toggle__track {
  width: 44px;
  height: 24px;
  border: var(--border);
  background: var(--color-linen-dark);
  padding: 2px;
  display: flex;
}
.toggle__track--on {
  background: var(--color-crimson);
  justify-content: flex-end;
}
.toggle__thumb {
  width: 18px;
  height: 18px;
  background: var(--color-ochre);
  border: var(--border);
}
</style>
