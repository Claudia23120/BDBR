<script setup lang="ts">
// A grey bar that shimmers while content loads. Decorative: screen readers get the
// "loading" status text from the skeleton that wraps it.
withDefaults(defineProps<{ width?: string; height?: string }>(), { width: '100%', height: '16px' })
</script>

<template>
  <span class="sk" :style="{ width, height }" aria-hidden="true" />
</template>

<style scoped>
.sk {
  display: block;
  background: linear-gradient(
    90deg,
    var(--color-linen-dark) 25%,
    var(--color-card) 50%,
    var(--color-linen-dark) 75%
  );
  background-size: 200% 100%;
  animation: sk-shimmer 1.4s ease-in-out infinite;
}
@keyframes sk-shimmer {
  from {
    background-position: 200% 0;
  }
  to {
    background-position: -200% 0;
  }
}
@media (prefers-reduced-motion: reduce) {
  .sk {
    animation: none;
  }
}
</style>
