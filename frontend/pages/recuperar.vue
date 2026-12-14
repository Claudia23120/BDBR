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
  <form @submit.prevent="submit">
    <h1>{{ t('recover.title') }}</h1>
    <p v-if="sent" role="status">{{ t('recover.sent') }}</p>
    <template v-else>
      <p>{{ t('recover.lead') }}</p>
      <FormField id="email" v-model="email" type="email" :label="t('login.email')" required />
      <p><BaseButton type="submit">{{ t('recover.submit') }}</BaseButton></p>
    </template>
    <p><NuxtLink to="/login">{{ t('recover.back') }}</NuxtLink></p>
  </form>
</template>
