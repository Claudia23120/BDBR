<script setup lang="ts">
// Plain text with a small diamond: deliberately NOT styled like a button.
withDefaults(defineProps<{ tone?: 'default' | 'muted' | 'alert' }>(), { tone: 'default' })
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
  gap: 0.5em;
  font-family: var(--font-title);
  font-size: 0.72rem;
  letter-spacing: 0.16em;
  text-transform: uppercase;
  color: var(--color-crimson);
}
.tag__diamond {
  width: 0.55em;
  height: 0.55em;
  background: currentColor;
  transform: rotate(45deg);
}
.tag--muted {
  color: #6b5a52;
}
.tag--alert {
  color: #a3410a;
}
</style>
