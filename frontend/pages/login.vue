<script setup lang="ts">
definePageMeta({ layout: 'blank' })

const { t } = useI18n()
const { signIn } = useAuth()

const email = ref('')
const password = ref('')
const showPassword = ref(false)
const failed = ref(false)
const busy = ref(false)

async function submit() {
  busy.value = true
  failed.value = false
  const ok = await signIn(email.value.trim(), password.value)
  busy.value = false
  if (ok) await navigateTo('/')
  else failed.value = true
}
</script>

<template>
  <form @submit.prevent="submit">
    <p class="kicker">{{ t('app.fullName') }}</p>
    <h1>{{ t('login.title') }}</h1>
    <FormField id="email" v-model="email" type="email" :label="t('login.email')" required />
    <FormField
      id="password"
      v-model="password"
      :type="showPassword ? 'text' : 'password'"
      :label="t('login.password')"
      :error="failed ? t('login.error') : undefined"
      required
    />
    <BaseToggle v-model="showPassword" :label="t('login.showPassword')" />
    <p><BaseButton type="submit" :disabled="busy">{{ t('login.submit') }}</BaseButton></p>
    <p><NuxtLink to="/recuperar">{{ t('login.forgot') }}</NuxtLink></p>
  </form>
</template>

<style scoped>
.kicker {
  margin: 0 0 var(--space-2);
  font-family: var(--font-title);
  font-size: 0.7rem;
  letter-spacing: 0.25em;
  text-transform: uppercase;
  color: var(--color-crimson-accent);
}
</style>
