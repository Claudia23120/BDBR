<script setup lang="ts">
// Plain text with a small diamond: deliberately NOT styled like a button.
withDefaults(defineProps<{ tone?: 'default' | 'ok' | 'muted' | 'alert' | 'light' }>(), { tone: 'default' })
</script>

<template>
  <span class="tag" :class="`tag--${tone}`">
    <span class="tag__diamond" aria-hidden="true" />
    <slot />
  </span>
</template>

<style scoped>
.tag {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  font-family: var(--font-title);
  font-size: 11px;
  letter-spacing: 0.16em;
  text-transform: uppercase;
  color: var(--color-crimson-accent);
}
.tag__diamond {
  flex: none;
  width: 8px;
  height: 8px;
  transform: rotate(45deg);
  border: 1px solid currentColor;
}
.tag--ok {
  color: var(--color-crimson);
}
.tag--ok .tag__diamond {
  background: var(--color-fire);
  border-color: var(--color-crimson);
}
.tag--muted {
  color: var(--color-muted);
}
.tag--light {
  color: var(--color-ochre);
}
.tag--alert {
  color: #a3410a;
}
</style>
