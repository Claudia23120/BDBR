<script setup lang="ts">
defineProps<{ kicker?: string; title: string; lead?: string; image?: string }>()
</script>

<template>
  <header
    class="hero"
    :style="image ? { backgroundImage: `linear-gradient(rgba(18,8,7,.78), rgba(18,8,7,.78)), url(${image})` } : undefined"
  >
    <div class="container">
      <p v-if="kicker" class="hero__kicker">{{ kicker }}</p>
      <h1 class="hero__title">{{ title }}</h1>
      <p v-if="lead" class="hero__lead">{{ lead }}</p>
    </div>
  </header>
</template>

<style scoped>
.hero {
  background: var(--color-night) center / cover;
  color: var(--color-ochre);
  padding: var(--space-5) 0;
}
.hero__kicker {
  margin: 0 0 var(--space-2);
  font-family: var(--font-title);
  font-size: 0.75rem;
  letter-spacing: 0.3em;
  text-transform: uppercase;
  color: var(--color-ochre-dark);
}
.hero__title {
  margin: 0 0 var(--space-2);
  font-size: clamp(1.6rem, 5vw, 2.6rem);
}
.hero__lead {
  margin: 0;
  font-style: italic;
  max-width: 40em;
}
</style>
