<script setup lang="ts">
const { t } = useI18n()
defineProps<{ title: string; subtitle?: string }>()
</script>

<template>
  <div class="lg">
    <div class="lg__bg" style="background-image: url(/img/bg-login.jpg)" />
    <main class="box">
      <img class="box__logo" src="/img/logo-crimson.png" alt="" width="110" height="110" />
      <div class="box__kicker">{{ t('app.tagline') }}</div>
      <h1>{{ title }}</h1>
      <p v-if="subtitle" class="box__sub">{{ subtitle }}</p>
      <slot />
      <p v-if="$slots.note" class="box__note"><slot name="note" /></p>
    </main>
    <p v-if="$slots.note" class="lg__note"><slot name="note" /></p>
  </div>
</template>

<style scoped>
.lg {
  position: relative;
  min-height: 100vh;
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  justify-items: center;
  align-content: center;
  background: var(--color-night);
  padding: 48px 20px;
  overflow: hidden;
}
.lg__bg {
  position: absolute;
  inset: 0;
  background-size: cover;
  background-position: center 40%;
  opacity: 0.5;
}
.lg::after {
  content: '';
  position: absolute;
  inset: 0;
  background: radial-gradient(ellipse at 50% 45%, rgba(18, 8, 7, 0.35), rgba(18, 8, 7, 0.92));
}
.box {
  position: relative;
  z-index: 2;
  width: 100%;
  max-width: 440px;
  background: var(--color-card);
  border: var(--border-ochre);
  outline: var(--border-ochre);
  outline-offset: 8px;
  padding: 38px 34px 30px;
}
.box__logo {
  margin: 0 auto 6px;
}
.box__kicker {
  text-align: center;
  font-family: var(--font-title);
  font-size: 12px;
  letter-spacing: 0.3em;
  text-transform: uppercase;
  color: var(--color-crimson-accent);
}
.box h1 {
  text-align: center;
  font-size: 27px;
  letter-spacing: 0.05em;
  color: var(--color-crimson);
  margin: 6px 0 4px;
}
.box__sub {
  text-align: center;
  font-style: italic;
  color: var(--color-ink-soft);
  margin-bottom: 26px;
}
.box__note {
  margin-top: 22px;
  padding-top: 18px;
  border-top: 1px solid var(--color-line);
  text-align: center;
  font-size: 15px;
  color: var(--color-muted);
}
.lg__note {
  display: none;
}

@media (max-width: 767px) {
  .box {
    outline: 0;
    padding: 26px 20px 22px;
  }
  .box__logo {
    width: 92px;
    height: 92px;
  }
  .box__kicker {
    font-size: 10.5px;
  }
  .box h1 {
    font-size: 23px;
  }
  .box__sub {
    margin-bottom: 20px;
  }
  .box__note {
    display: none;
  }
  .lg__note {
    position: relative;
    z-index: 2;
    display: block;
    margin-top: 18px;
    text-align: center;
    font-size: 15px;
    color: var(--color-ochre-dark);
  }
}
</style>
