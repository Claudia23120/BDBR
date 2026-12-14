<script setup lang="ts">
const { t } = useI18n()
</script>

<template>
  <div class="cols" role="status" aria-busy="true">
    <span class="visually-hidden">{{ t('common.loading') }}</span>
    <div class="left">
      <div class="info">
        <div><SkeletonBlock width="40%" height="12px" /><SkeletonBlock width="70%" height="18px" class="gap" /></div>
        <div><SkeletonBlock width="40%" height="12px" /><SkeletonBlock width="70%" height="18px" class="gap" /></div>
      </div>
      <SkeletonBlock width="30%" height="12px" />
      <SkeletonBlock width="55%" height="34px" class="gap" />
      <SkeletonBlock height="16px" class="gap" />
      <SkeletonBlock height="16px" class="gap" />
      <SkeletonBlock width="70%" height="16px" class="gap" />
    </div>
    <div class="right">
      <div class="panel">
        <SkeletonBlock width="35%" height="12px" />
        <SkeletonBlock width="50%" height="44px" class="gap" />
        <SkeletonBlock height="44px" class="gap" />
      </div>
      <div class="panel">
        <SkeletonBlock width="45%" height="22px" />
        <SkeletonBlock height="36px" class="gap" />
        <SkeletonBlock height="36px" class="gap" />
      </div>
    </div>
  </div>
</template>

<style scoped>
.cols {
  display: flex;
  flex-wrap: wrap;
  gap: 40px;
  align-items: flex-start;
}
.left {
  flex: 999 1 600px;
  min-width: 0;
}
.right {
  flex: 1 1 340px;
  min-width: 0;
}
.info {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  border-top: var(--border);
  border-left: var(--border);
  margin-bottom: 44px;
}
.info div {
  padding: 16px 18px;
  background: var(--color-card);
  border-right: var(--border);
  border-bottom: var(--border);
}
.panel {
  padding: 26px;
  margin-bottom: 24px;
  background: var(--color-card);
  border: var(--border);
}
.gap {
  margin-top: 14px;
}
@media (max-width: 767px) {
  .cols {
    gap: 16px;
  }
  .left,
  .right {
    flex-basis: 100%;
  }
  .info {
    margin-bottom: 22px;
  }
}
</style>
