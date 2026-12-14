<script setup lang="ts">
withDefaults(
  defineProps<{
    variant?: 'primary' | 'fire' | 'ghost'
    size?: 'md' | 'sm'
    type?: 'button' | 'submit'
    block?: boolean
    disabled?: boolean
  }>(),
  { variant: 'primary', size: 'md', type: 'button', block: false, disabled: false },
)
</script>

<template>
  <button
    class="btn"
    :class="[`btn--${variant}`, `btn--${size}`, { 'btn--block': block }]"
    :type="type"
    :disabled="disabled"
  >
    <slot />
  </button>
</template>

<style scoped>
.btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 10px;
  min-height: var(--tap-size);
  padding: 11px 22px;
  border: 1px solid var(--color-fire);
  background: var(--color-crimson);
  color: var(--color-ochre);
  font-family: var(--font-title);
  font-size: 13px;
  letter-spacing: 0.14em;
  text-transform: uppercase;
  text-decoration: none;
  cursor: pointer;
}
.btn:hover:not(:disabled) {
  background: var(--color-crimson-accent);
}
.btn--ghost {
  background: transparent;
  color: var(--color-crimson);
  border-color: var(--color-crimson-accent);
}
.btn--ghost:hover:not(:disabled) {
  background: var(--color-linen-dark);
}
.btn--fire {
  background: var(--color-fire);
  color: var(--color-night);
}
.btn--fire:hover:not(:disabled) {
  background: var(--color-fire-hover);
}
.btn--sm {
  min-height: 40px;
  padding: 8px 14px;
  font-size: 11.5px;
}
.btn--block {
  width: 100%;
}
.btn:disabled {
  opacity: 0.45;
  cursor: not-allowed;
}
@media (max-width: 767px) {
  .btn {
    min-height: 48px;
    font-size: 12.5px;
  }
  .btn--sm {
    min-height: var(--tap-size);
  }
}
</style>
