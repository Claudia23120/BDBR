<script setup lang="ts">
defineProps<{
  id: string
  label: string
  modelValue: string
  options: { value: string; label: string }[]
}>()
const emit = defineEmits<{ 'update:modelValue': [value: string] }>()
</script>

<template>
  <div class="field">
    <label class="field__label" :for="id">{{ label }}</label>
    <select
      :id="id"
      class="field__select"
      :value="modelValue"
      @change="emit('update:modelValue', ($event.target as HTMLSelectElement).value)"
    >
      <option v-for="o in options" :key="o.value" :value="o.value">{{ o.label }}</option>
    </select>
  </div>
</template>

<style scoped>
.field {
  display: flex;
  flex-direction: column;
  gap: var(--space-1);
}
.field__label {
  font-family: var(--font-title);
  font-size: 11.5px;
  letter-spacing: 0.18em;
  text-transform: uppercase;
  color: var(--color-crimson-accent);
}
.field__select {
  min-height: var(--tap-size);
  padding: 0 44px 0 12px;
  border: var(--border);
  color: var(--color-ink);
  font: inherit;
  font-size: 18px;
  appearance: none;
  -webkit-appearance: none;
  /* Own chevron, kept away from the right edge */
  background-color: var(--color-card);
  background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 12 8'%3E%3Cpath d='M1 1.5l5 5 5-5' fill='none' stroke='%236d1412' stroke-width='1.6'/%3E%3C/svg%3E");
  background-repeat: no-repeat;
  background-position: right 16px center;
  background-size: 12px 8px;
  cursor: pointer;
}
</style>
