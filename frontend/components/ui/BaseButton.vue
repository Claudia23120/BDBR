<script setup lang="ts">
withDefaults(
  defineProps<{
    variant?: 'primary' | 'fire' | 'ghost'
    type?: 'button' | 'submit'
    disabled?: boolean
  }>(),
  { variant: 'primary', type: 'button', disabled: false },
)
</script>

<template>
  <button class="btn" :class="`btn--${variant}`" :type="type" :disabled="disabled">
    <slot />
  </button>
</template>

<style scoped>
.btn {
  min-height: var(--tap-size);
  padding: 0 var(--space-4);
  border: var(--border);
  font-family: var(--font-title);
  font-size: 0.8rem;
  font-weight: 600;
  letter-spacing: 0.18em;
  text-transform: uppercase;
  cursor: pointer;
}
.btn--primary {
  background: var(--color-crimson);
  color: var(--color-ochre);
}
.btn--fire {
  background: var(--color-fire);
  border-color: var(--color-fire);
  color: var(--color-night);
}
.btn--ghost {
  background: transparent;
  color: var(--color-crimson);
}
.btn:disabled {
  opacity: 0.45;
  cursor: not-allowed;
}
</style>
