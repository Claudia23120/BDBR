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
  <AuthBox
    v-if="session"
    :title="t('newPassword.title')"
    :subtitle="t('newPassword.lead')"
  >
    <form @submit.prevent="submit">
      <FormField
        id="password"
        v-model="password"
        type="password"
        :label="t('login.password')"
        :hint="t('newPassword.hint')"
        :error="failed ? t('newPassword.error') : undefined"
        required
      />
      <BaseButton type="submit" block>{{ t('newPassword.submit') }}</BaseButton>
    </form>
  </AuthBox>
  <AuthBox v-else :title="t('newPassword.expiredTitle')" :subtitle="t('newPassword.expired')">
    <p class="back"><NuxtLink to="/login">{{ t('recover.back') }}</NuxtLink></p>
  </AuthBox>
</template>

<style scoped>
.back {
  text-align: center;
  font-size: 15px;
  color: var(--color-crimson-accent);
}
</style>
