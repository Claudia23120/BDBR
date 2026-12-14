<script setup lang="ts">
const { t } = useI18n()
</script>

<template>
  <div class="card" role="status" aria-busy="true">
    <span class="visually-hidden">{{ t('common.loading') }}</span>
    <div class="date"><SkeletonBlock width="44px" height="40px" /></div>
    <div class="main">
      <SkeletonBlock width="60%" height="24px" />
      <SkeletonBlock width="40%" height="16px" class="gap" />
      <SkeletonBlock width="85%" height="16px" class="gap" />
    </div>
    <div class="side"><SkeletonBlock width="70px" height="34px" /></div>
  </div>
</template>

<style scoped>
.card {
  display: flex;
  align-items: stretch;
  margin-bottom: 16px;
  background: var(--color-card);
  border: var(--border);
}
.date {
  flex: 0 0 110px;
  display: grid;
  place-items: center;
  padding: 16px 10px;
  background: var(--color-linen-dark);
}
.main {
  flex: 1;
  min-width: 0;
  padding: 20px 24px;
}
.gap {
  margin-top: 12px;
}
.side {
  flex: 0 0 200px;
  display: grid;
  align-content: center;
  padding: 20px 24px;
  border-left: 1px solid var(--color-line);
}
@media (max-width: 767px) {
  .card {
    margin-bottom: 12px;
  }
  .date {
    flex-basis: 70px;
  }
  .main {
    padding: 14px;
  }
  .side {
    display: none;
  }
}
</style>
