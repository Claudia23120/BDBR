<template>
  <div>
    <AppNav />
    <main class="main">
      <slot />
    </main>
    <AppFooter />
  </div>
</template>

<style scoped>
/* Leave room for the fixed bottom tab bar on mobile */
@media (max-width: 767px) {
  .main {
    min-height: calc(100vh - 60px);
    padding-bottom: 72px;
  }
}
</style>
