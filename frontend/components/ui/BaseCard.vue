<template>
  <article class="card">
    <slot />
  </article>
</template>

<style scoped>
.card {
  background: var(--color-card);
  border: var(--border);
  padding: 28px;
  margin-bottom: 24px;
}
@media (max-width: 767px) {
  .card {
    padding: 18px;
    margin-bottom: 16px;
  }
}
</style>
