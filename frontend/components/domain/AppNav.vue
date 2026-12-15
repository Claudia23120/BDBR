<script setup lang="ts">
const { t } = useI18n()
const { me } = useAuth()
const route = useRoute()

const items = computed(() => navItemsFor(me.value?.role))
// On desktop the profile lives in the user chip, not in the link list
const links = computed(() => items.value.filter((i) => i.key !== 'profile'))
const fullName = computed(() => `${me.value?.first_name ?? ''} ${me.value?.last_name ?? ''}`.trim())
</script>

<template>
  <div>
    <nav class="nav" :aria-label="t('nav.label')">
      <div class="nav__in">
        <NuxtLink class="nav__brand" to="/" :aria-label="t('app.fullName')">
          <img src="/img/logo-mark-ocre.png" alt="" height="44" />
          <span class="nav__wordmark">
            <span class="nav__top">{{ t('app.brandTop') }}</span>
            <span class="nav__name">{{ t('app.brandName') }}</span>
          </span>
        </NuxtLink>
        <ul class="nav__links">
          <li v-for="item in links" :key="item.key">
            <NuxtLink
              class="nav__link"
              :class="{ 'nav__link--on': isNavActive(item, route.path) }"
              :to="item.to"
            >
              {{ t(item.labelKey) }}
            </NuxtLink>
          </li>
        </ul>
        <NuxtLink
          class="nav__me"
          active-class="nav__me--on"
          to="/perfil"
          :aria-label="t('nav.myProfile')"
        >
          <UserAvatar :name="fullName || '?'" variant="round" />
          <span>
            {{ me?.first_name }}
            <small>{{ me?.role === 'admin' ? t('nav.roleAdmin') : t('nav.roleMember') }}</small>
          </span>
        </NuxtLink>
      </div>
    </nav>

    <nav class="tabbar" :aria-label="t('nav.label')">
      <NuxtLink
        v-for="item in items"
        :key="item.key"
        class="tabbar__item"
        :class="{ 'tabbar__item--on': isNavActive(item, route.path) }"
        :to="item.to"
      >
        <svg viewBox="0 0 24 24" aria-hidden="true">
          <template v-if="item.key === 'events'">
            <path d="M12 3c1 3 4 4.5 4 8a4 4 0 0 1-8 0c0-1.6.7-2.6 1.5-3.6C10 9 11 9.5 11.5 10 12.5 8 12 5.5 12 3z" />
            <path d="M8 20h8" />
          </template>
          <template v-else-if="item.key === 'calendar'">
            <rect x="4" y="5" width="16" height="15" />
            <path d="M4 10h16M9 3v4M15 3v4" />
          </template>
          <template v-else-if="item.key === 'rehearsals'">
            <path d="M9 18V6l10-2v12" />
            <circle cx="7" cy="18" r="2.2" />
            <circle cx="17" cy="16" r="2.2" />
          </template>
          <template v-else-if="item.key === 'groups'">
            <circle cx="12" cy="12" r="3" />
            <path d="M12 3v3M12 18v3M3 12h3M18 12h3M5.6 5.6l2.1 2.1M16.3 16.3l2.1 2.1M5.6 18.4l2.1-2.1M16.3 7.7l2.1-2.1" />
          </template>
          <template v-else-if="item.key === 'members'">
            <circle cx="9" cy="9" r="3" />
            <circle cx="17" cy="10" r="2.4" />
            <path d="M3 20c0-3.5 2.7-6 6-6s6 2.5 6 6M15.5 14.5c3 0 5.5 2 5.5 5.5" />
          </template>
          <template v-else>
            <circle cx="12" cy="8" r="4" />
            <path d="M4 21c0-4.4 3.6-7 8-7s8 2.6 8 7" />
          </template>
        </svg>
        {{ t(item.shortKey ?? item.labelKey) }}
      </NuxtLink>
    </nav>
  </div>
</template>

<style scoped>
.nav {
  position: sticky;
  top: 0;
  z-index: 20;
  background: var(--color-night);
  color: var(--color-ochre);
  border-bottom: 1px solid rgba(237, 208, 168, 0.18);
}
.nav__in {
  max-width: 1180px;
  margin: 0 auto;
  padding: 10px 32px;
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 12px 28px;
}
.nav__brand {
  display: flex;
  align-items: center;
  gap: 14px;
  text-decoration: none;
  color: var(--color-ochre);
}
.nav__brand img {
  width: auto;
  height: 44px;
}
.nav__wordmark {
  display: flex;
  flex-direction: column;
  gap: 3px;
  line-height: 1;
  font-family: var(--font-title);
  text-transform: uppercase;
}
.nav__top {
  font-size: 9.5px;
  letter-spacing: 0.2em;
  color: var(--color-ochre-dark);
}
.nav__name {
  font-size: 19px;
  letter-spacing: 0.2em;
}
.nav__links {
  display: flex;
  flex-wrap: wrap;
  gap: 4px 26px;
  margin-left: auto;
}
.nav__link {
  display: inline-block;
  padding: 12px 0 8px;
  font-family: var(--font-title);
  font-size: 12.5px;
  letter-spacing: 0.16em;
  text-transform: uppercase;
  text-decoration: none;
  color: var(--color-ochre);
  opacity: 0.75;
  border-bottom: 2px solid transparent;
}
.nav__link:hover,
.nav__link--on {
  opacity: 1;
}
.nav__link--on {
  border-color: var(--color-fire);
}
.nav__me {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 4px 0;
  font-size: 15px;
  color: var(--color-ochre-dark);
  text-decoration: none;
  border-bottom: 2px solid transparent;
}
.nav__me:hover,
.nav__me--on {
  color: var(--color-ochre);
  border-color: var(--color-fire);
}
.nav__me small {
  display: block;
  font-size: 12px;
  line-height: 1.1;
  letter-spacing: 0.04em;
  color: var(--color-fire);
}

.tabbar {
  display: none;
}
@media (max-width: 767px) {
  .nav {
    display: none;
  }
  .tabbar {
    position: fixed;
    inset: auto 0 0 0;
    z-index: 50;
    display: grid;
    grid-auto-flow: column;
    grid-auto-columns: minmax(0, 1fr);
    background: var(--color-night);
    border-top: 1px solid rgba(237, 208, 168, 0.2);
    padding-bottom: 6px;
  }
  .tabbar__item {
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    gap: 3px;
    min-height: 58px;
    text-decoration: none;
    color: var(--color-ochre-dark);
    font-family: var(--font-title);
    font-size: 10px;
    letter-spacing: 0.12em;
    text-transform: uppercase;
    border-top: 2px solid transparent;
  }
  .tabbar__item svg {
    width: 22px;
    height: 22px;
    stroke: currentColor;
    fill: none;
    stroke-width: 1.5;
  }
  .tabbar__item--on {
    color: var(--color-ochre);
    border-color: var(--color-fire);
  }
}
</style>
