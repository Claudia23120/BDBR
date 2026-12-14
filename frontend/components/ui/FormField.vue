<script setup lang="ts">
const props = defineProps<{
  id: string
  label: string
  modelValue?: string
  type?: string
  placeholder?: string
  hint?: string
  error?: string
  required?: boolean
  disabled?: boolean
  multiline?: boolean
}>()
const emit = defineEmits<{ 'update:modelValue': [value: string] }>()
const slots = useSlots()

const describedBy = () =>
  [props.hint ? `${props.id}-hint` : '', props.error ? `${props.id}-error` : '']
    .filter(Boolean)
    .join(' ') || undefined
</script>

<template>
  <div class="field">
    <label class="field__label" :for="id">{{ label }}</label>
    <span class="field__control">
      <textarea
        v-if="multiline"
        :id="id"
        class="field__input field__input--area"
        :value="modelValue"
        :placeholder="placeholder"
        :required="required"
        :disabled="disabled"
        rows="4"
        @input="emit('update:modelValue', ($event.target as HTMLTextAreaElement).value)"
      />
      <input
        v-else
        :id="id"
        class="field__input"
        :class="{ 'field__input--append': slots.append }"
        :type="type ?? 'text'"
        :value="modelValue"
        :placeholder="placeholder"
        :required="required"
        :disabled="disabled"
        :aria-invalid="error ? 'true' : undefined"
        :aria-describedby="describedBy()"
        @input="emit('update:modelValue', ($event.target as HTMLInputElement).value)"
      />
      <span v-if="slots.append" class="field__append"><slot name="append" /></span>
    </span>
    <p v-if="hint" :id="`${id}-hint`" class="field__hint">{{ hint }}</p>
    <p v-if="error" :id="`${id}-error`" class="field__error" role="alert">{{ error }}</p>
  </div>
</template>

<style scoped>
.field {
  display: flex;
  flex-direction: column;
  gap: 6px;
  margin-bottom: 14px;
}
.field__label {
  font-family: var(--font-title);
  font-size: 11.5px;
  letter-spacing: 0.18em;
  text-transform: uppercase;
  color: var(--color-crimson-accent);
}
.field__control {
  position: relative;
  display: block;
}
.field__input {
  width: 100%;
  min-height: var(--tap-size);
  padding: 9px 12px;
  border: var(--border);
  background: var(--color-card);
  color: var(--color-ink);
  font-size: 18px;
}
.field__input--area {
  min-height: 110px;
  resize: vertical;
  line-height: 1.45;
}
.field__input:disabled {
  background: var(--color-linen-dark);
  color: var(--color-muted);
}
.field__input--append {
  padding-right: 96px;
}
.field__append {
  position: absolute;
  inset: 4px 4px 4px auto;
  display: flex;
}
.field__hint,
.field__error {
  font-size: 15px;
  color: var(--color-muted);
}
.field__error {
  color: #a3410a;
}
@media (max-width: 767px) {
  .field__input {
    min-height: 48px;
    font-size: 17px;
  }
}
</style>
