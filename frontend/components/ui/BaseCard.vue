<template>
  <article class="card">
    <slot />
  </article>
</template>

<style scoped>
.card {
  background: var(--color-card);
  border: var(--border);
  padding: var(--space-3);
}
</style>
