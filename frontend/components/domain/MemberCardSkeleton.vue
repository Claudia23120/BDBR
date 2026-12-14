<template>
  <div class="m" aria-hidden="true">
    <SkeletonBlock class="av" width="64px" height="64px" />
    <div class="text">
      <SkeletonBlock width="70%" height="22px" />
      <SkeletonBlock width="45%" height="16px" class="gap" />
    </div>
  </div>
</template>

<style scoped>
.m {
  display: flex;
  flex-direction: column;
  gap: 12px;
  padding: 24px 22px;
  background: var(--color-card);
  border: var(--border);
}
.gap {
  margin-top: 10px;
}
@media (max-width: 767px) {
  .m {
    flex-direction: row;
    align-items: center;
    gap: 14px;
    padding: 12px 14px;
  }
  .av {
    width: 44px !important;
    height: 44px !important;
  }
  .text {
    flex: 1;
  }
}
</style>
