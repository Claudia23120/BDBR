<template>
  <div class="shell">
    <AppNav />
    <main class="shell__main">
      <slot />
    </main>
  </div>
</template>

<style scoped>
.shell__main {
  min-height: 100vh;
}
/* Leave room for the fixed bottom tab bar on mobile */
@media (max-width: 767px) {
  .shell__main {
    padding-bottom: 72px;
  }
}
</style>
