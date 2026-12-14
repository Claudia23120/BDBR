<script setup lang="ts">
// Desktop: dark hero with background image. Mobile: compact top bar.
withDefaults(
  defineProps<{
    kicker?: string
    title: string
    lead?: string
    subtitle?: string
    /** Title for the compact mobile bar when it differs (e.g. "Agenda") */
    mobileTitle?: string
    image?: string
    /** "← label" link above the title; on mobile a back arrow in the top bar */
    backTo?: string
    backLabel?: string
  }>(),
  { image: '/img/bg-head.jpg' },
)
</script>

<template>
  <div>
    <header class="hero">
      <div class="hero__bg" :style="{ backgroundImage: `url(${image})` }" />
      <div class="hero__in">
        <NuxtLink v-if="backTo" class="hero__back" :to="backTo">← {{ backLabel }}</NuxtLink>
        <div v-if="kicker" class="hero__kicker">{{ kicker }}</div>
        <h1 class="hero__title">{{ title }}</h1>
        <p v-if="lead" class="hero__lead">{{ lead }}</p>
        <div v-if="$slots.chips" class="hero__chips"><slot name="chips" /></div>
      </div>
    </header>
    <div class="mbar">
      <NuxtLink v-if="backTo" class="mbar__back" :to="backTo" :aria-label="backLabel">‹</NuxtLink>
      <img v-else src="/img/logo-ocre.png" alt="" width="36" height="36" />
      <p class="mbar__title">
        {{ mobileTitle ?? title }}<small>{{ subtitle ?? kicker }}</small>
      </p>
      <div v-if="$slots.action" class="mbar__action"><slot name="action" /></div>
    </div>
  </div>
</template>

<style scoped>
.hero {
  position: relative;
  overflow: hidden;
  background: var(--color-night);
  color: var(--color-ochre);
}
.hero__bg {
  position: absolute;
  inset: 0;
  background-size: cover;
  background-position: center 40%;
  opacity: 0.5;
}
.hero::after {
  content: '';
  position: absolute;
  inset: 0;
  background: linear-gradient(180deg, rgba(18, 8, 7, 0.55), rgba(18, 8, 7, 0.92));
}
.hero__in {
  position: relative;
  z-index: 2;
  max-width: 1180px;
  margin: 0 auto;
  padding: 64px 32px 56px;
}
.hero__kicker {
  font-family: var(--font-title);
  font-size: 13px;
  letter-spacing: 0.32em;
  text-transform: uppercase;
  color: var(--color-fire);
}
.hero__title {
  font-size: clamp(36px, 5vw, 64px);
  line-height: 1.05;
  letter-spacing: 0.04em;
  margin: 14px 0;
}
.hero__lead {
  font-style: italic;
  font-size: 21px;
  max-width: 640px;
  opacity: 0.92;
}

.hero__back {
  display: inline-block;
  margin-bottom: 22px;
  font-family: var(--font-title);
  font-size: 12px;
  letter-spacing: 0.18em;
  text-transform: uppercase;
  color: var(--color-ochre-dark);
  text-decoration: none;
}
.hero__back:hover {
  color: var(--color-ochre);
}
.hero__chips {
  display: flex;
  flex-wrap: wrap;
  gap: 10px 16px;
  margin-top: 6px;
}

.mbar {
  display: none;
}
@media (max-width: 767px) {
  .hero {
    display: none;
  }
  .mbar {
    position: sticky;
    top: 0;
    z-index: 30;
    display: flex;
    align-items: center;
    gap: 12px;
    min-height: 60px;
    padding: 12px 16px;
    background: var(--color-night);
    color: var(--color-ochre);
    border-bottom: 1px solid rgba(237, 208, 168, 0.18);
  }
  .mbar img {
    flex: none;
  }
  .mbar__back {
    flex: none;
    width: 44px;
    height: 44px;
    margin-left: -10px;
    display: grid;
    place-items: center;
    font-family: var(--font-title);
    font-size: 30px;
    color: var(--color-ochre);
    text-decoration: none;
  }
  .mbar__title {
    flex: 1;
    font-family: var(--font-title);
    font-size: 19px;
    letter-spacing: 0.08em;
    line-height: 1.15;
  }
  .mbar__action {
    flex: none;
  }
  .mbar__title small {
    display: block;
    font-family: var(--font-body);
    font-size: 13px;
    letter-spacing: 0.02em;
    color: var(--color-ochre-dark);
  }
}
</style>
