<script setup lang="ts">
const { t } = useI18n()
const { me } = useAuth()
const items = computed(() => navItemsFor(me.value?.role))
</script>

<template>
  <nav class="nav" :aria-label="t('nav.label')">
    <div class="nav__inner container">
      <span class="nav__brand">{{ t('app.name') }}</span>
      <ul class="nav__list">
        <li v-for="item in items" :key="item.key">
          <NuxtLink class="nav__link" active-class="nav__link--active" :to="item.to">
            {{ t(item.labelKey) }}
          </NuxtLink>
        </li>
      </ul>
    </div>
  </nav>
</template>

<style scoped>
.nav {
  background: var(--color-night);
  color: var(--color-ochre);
  border-bottom: var(--border);
}
.nav__inner {
  display: flex;
  align-items: center;
  gap: var(--space-4);
}
.nav__brand {
  font-family: var(--font-title);
  letter-spacing: 0.2em;
  text-transform: uppercase;
  font-size: 0.8rem;
}
.nav__list {
  display: flex;
  list-style: none;
  margin: 0;
  padding: 0;
}
.nav__link {
  display: flex;
  align-items: center;
  justify-content: center;
  min-height: var(--tap-size);
  padding: 0 var(--space-3);
  color: var(--color-ochre);
  text-decoration: none;
  font-family: var(--font-title);
  font-size: 0.75rem;
  letter-spacing: 0.16em;
  text-transform: uppercase;
  border-bottom: 3px solid transparent;
}
.nav__link--active {
  border-bottom-color: var(--color-fire);
  color: var(--color-fire);
}

/* Mobile: tab bar at the bottom */
@media (max-width: 767px) {
  .nav {
    position: fixed;
    inset: auto 0 0 0;
    border-bottom: 0;
    border-top: var(--border);
    z-index: 50;
  }
  .nav__inner {
    padding: 0;
  }
  .nav__brand {
    display: none;
  }
  .nav__list {
    width: 100%;
  }
  .nav__list li {
    flex: 1;
  }
  .nav__link {
    padding: 0;
    min-height: 56px;
    font-size: 0.65rem;
  }
}
</style>
