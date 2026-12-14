<script setup lang="ts">
definePageMeta({ layout: 'blank' })

const { t } = useI18n()
const { $supabase } = useNuxtApp()

const email = ref('')
const sent = ref(false)

async function submit() {
  // Same answer whether or not the address exists, so accounts can't be probed.
  await $supabase.auth.resetPasswordForEmail(email.value.trim(), {
    redirectTo: `${window.location.origin}/nova-contrasenya`,
  })
  sent.value = true
}
</script>

<template>
  <AuthBox :title="t('recover.title')" :subtitle="sent ? undefined : t('recover.lead')">
    <p v-if="sent" class="sent" role="status">{{ t('recover.sent') }}</p>
    <form v-else @submit.prevent="submit">
      <FormField
        id="email"
        v-model="email"
        type="email"
        :label="t('login.email')"
        :placeholder="t('login.emailPlaceholder')"
        required
      />
      <BaseButton type="submit" block>{{ t('recover.submit') }}</BaseButton>
    </form>
    <p class="back"><NuxtLink to="/login">{{ t('recover.back') }}</NuxtLink></p>
  </AuthBox>
</template>

<style scoped>
.sent {
  text-align: center;
  margin-bottom: 18px;
}
.back {
  margin-top: 18px;
  text-align: center;
  font-size: 15px;
  color: var(--color-crimson-accent);
}
</style>
