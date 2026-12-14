<script setup lang="ts">
const { t } = useI18n()
const { me } = useAuth()

const items = computed(() => navItemsFor(me.value?.role))
// On desktop the profile lives in the user chip, not in the link list
const links = computed(() => items.value.filter((i) => i.key !== 'profile'))
const fullName = computed(() => `${me.value?.first_name ?? ''} ${me.value?.last_name ?? ''}`.trim())
</script>

<template>
  <div>
    <nav class="nav" :aria-label="t('nav.label')">
      <div class="nav__in">
        <NuxtLink class="nav__brand" to="/">
          <img src="/img/logo-ocre.png" alt="" width="40" height="40" />
          <span>BDBR<small>{{ t('app.tagline') }}</small></span>
        </NuxtLink>
        <ul class="nav__links">
          <li v-for="item in links" :key="item.key">
            <NuxtLink class="nav__link" active-class="nav__link--on" :to="item.to">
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
        active-class="tabbar__item--on"
        :to="item.to"
      >
        <svg viewBox="0 0 24 24" aria-hidden="true">
          <template v-if="item.key === 'members'">
            <circle cx="9" cy="9" r="3" />
            <circle cx="17" cy="10" r="2.4" />
            <path d="M3 20c0-3.5 2.7-6 6-6s6 2.5 6 6M15.5 14.5c3 0 5.5 2 5.5 5.5" />
          </template>
          <template v-else-if="item.key === 'profile'">
            <circle cx="12" cy="8" r="4" />
            <path d="M4 21c0-4.4 3.6-7 8-7s8 2.6 8 7" />
          </template>
          <template v-else>
            <path d="M12 3l8 3v6c0 4.5-3.2 7.6-8 9-4.8-1.4-8-4.5-8-9V6z" />
            <path d="M9 12l2 2 4-4" />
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
  gap: 12px;
  text-decoration: none;
  font-family: var(--font-title);
  font-size: 15px;
  letter-spacing: 0.14em;
}
.nav__brand small {
  display: block;
  font-family: var(--font-body);
  font-size: 13px;
  letter-spacing: 0.04em;
  color: var(--color-ochre-dark);
  margin-top: 1px;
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
