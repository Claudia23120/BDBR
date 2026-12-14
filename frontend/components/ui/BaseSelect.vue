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
  font-size: 0.72rem;
  letter-spacing: 0.16em;
  text-transform: uppercase;
}
.field__select {
  min-height: var(--tap-size);
  padding: 0 var(--space-2);
  border: var(--border);
  background: var(--color-card);
  color: var(--color-ink);
  font: inherit;
}
</style>
