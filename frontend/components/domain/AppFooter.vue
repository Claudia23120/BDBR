<script setup lang="ts">
const { t } = useI18n()
</script>

<template>
  <footer class="foot">
    <img src="/img/logo-ocre.png" alt="" width="84" height="84" />
    <div class="foot__rombes" aria-hidden="true"><i /><i class="foot__main" /><i /></div>
    {{ t('app.fullName') }}
    <small>{{ t('app.footerNote') }}</small>
  </footer>
</template>

<style scoped>
.foot {
  background: var(--color-night);
  color: var(--color-ochre-dark);
  text-align: center;
  padding: 44px 20px 36px;
  font-size: 15px;
}
.foot img {
  margin: 0 auto 14px;
  opacity: 0.9;
}
.foot small {
  display: block;
  margin-top: 10px;
  font-size: 13.5px;
  opacity: 0.75;
}
.foot__rombes {
  display: flex;
  justify-content: center;
  gap: 14px;
  margin-bottom: 14px;
}
.foot__rombes i {
  width: 10px;
  height: 10px;
  transform: rotate(45deg);
  border: var(--border);
}
.foot__rombes .foot__main {
  width: 14px;
  height: 14px;
  background: var(--color-fire);
  border-color: var(--color-fire);
}
/* Mobile has no footer: the tab bar takes its place */
@media (max-width: 767px) {
  .foot {
    display: none;
  }
}
</style>
