<script setup lang="ts">
import { computed } from 'vue'

const props = withDefaults(
  defineProps<{ name: string; variant?: 'rombe' | 'round'; size?: 'sm' | 'md' | 'lg' }>(),
  { variant: 'rombe', size: 'md' },
)

const initials = computed(() =>
  props.name
    .trim()
    .split(/\s+/)
    .filter(Boolean)
    .slice(0, 2)
    .map((part) => part[0].toUpperCase())
    .join(''),
)
</script>

<template>
  <span class="avatar" :class="[`avatar--${variant}`, `avatar--${size}`]" role="img" :aria-label="name">
    <span class="avatar__shape"
      ><b>{{ initials }}</b></span
    >
  </span>
</template>

<style scoped>
.avatar {
  flex: none;
  display: grid;
  place-items: center;
  font-family: var(--font-title);
}
.avatar b {
  font-weight: 500;
}

/* Diamond (members list, profile) */
.avatar--rombe.avatar--md {
  width: 64px;
  height: 64px;
}
.avatar--rombe.avatar--sm {
  width: 44px;
  height: 44px;
}
.avatar--rombe.avatar--lg {
  width: 120px;
  height: 120px;
}
.avatar--rombe .avatar__shape {
  display: grid;
  place-items: center;
  transform: rotate(45deg);
  border: var(--border);
  background: var(--color-linen-dark);
  color: var(--color-crimson);
}
.avatar--rombe.avatar--md .avatar__shape {
  width: 46px;
  height: 46px;
}
.avatar--rombe.avatar--sm .avatar__shape {
  width: 32px;
  height: 32px;
}
.avatar--rombe.avatar--lg .avatar__shape {
  width: 84px;
  height: 84px;
  background: var(--color-crimson);
  color: var(--color-ochre);
  box-shadow:
    0 0 0 6px var(--color-card),
    0 0 0 7px var(--color-ochre-dark);
}
.avatar--rombe b {
  transform: rotate(-45deg);
}
.avatar--rombe.avatar--md b {
  font-size: 16px;
}
.avatar--rombe.avatar--sm b {
  font-size: 12px;
}
.avatar--rombe.avatar--lg b {
  font-size: 30px;
}

/* Round (top bar) */
.avatar--round .avatar__shape {
  width: 34px;
  height: 34px;
  border-radius: 50%;
  border: 1px solid var(--color-ochre-dark);
  background: var(--color-crimson);
  color: var(--color-ochre);
  display: grid;
  place-items: center;
  font-size: 12px;
}
</style>
