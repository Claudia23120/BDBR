<script setup lang="ts">
// Landing page for invitation and password-recovery links.
definePageMeta({ layout: 'blank' })

const { t } = useI18n()
const { $supabase } = useNuxtApp()
const { session, loadMe } = useAuth()

const password = ref('')
const failed = ref(false)

async function submit() {
  failed.value = false
  const { error } = await $supabase.auth.updateUser({ password: password.value })
  if (error) {
    failed.value = true
    return
  }
  if (await loadMe()) await navigateTo('/')
  else await navigateTo('/login')
}
</script>

<template>
  <form v-if="session" @submit.prevent="submit">
    <h1>{{ t('newPassword.title') }}</h1>
    <p>{{ t('newPassword.lead') }}</p>
    <FormField
      id="password"
      v-model="password"
      type="password"
      :label="t('login.password')"
      :hint="t('newPassword.hint')"
      :error="failed ? t('newPassword.error') : undefined"
      required
    />
    <p><BaseButton type="submit">{{ t('newPassword.submit') }}</BaseButton></p>
  </form>
  <div v-else>
    <h1>{{ t('newPassword.expiredTitle') }}</h1>
    <p>{{ t('newPassword.expired') }}</p>
    <NuxtLink to="/login">{{ t('recover.back') }}</NuxtLink>
  </div>
</template>
