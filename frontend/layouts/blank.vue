<template>
  <main class="blank">
    <div class="blank__panel">
      <slot />
    </div>
  </main>
</template>

<style scoped>
.blank {
  min-height: 100vh;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: var(--space-3);
  background: var(--color-night);
}
.blank__panel {
  width: min(420px, 100%);
  background: var(--color-card);
  border: var(--border);
  padding: var(--space-4);
}
</style>
