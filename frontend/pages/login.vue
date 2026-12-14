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
  <AuthBox :title="t('login.title')" :subtitle="t('login.subtitle')">
    <form @submit.prevent="submit">
      <FormField
        id="email"
        v-model="email"
        type="email"
        :label="t('login.email')"
        :placeholder="t('login.emailPlaceholder')"
        required
      />
      <FormField
        id="password"
        v-model="password"
        :type="showPassword ? 'text' : 'password'"
        :label="t('login.password')"
        :error="failed ? t('login.error') : undefined"
        required
      >
        <template #append>
          <button
            class="show"
            type="button"
            :aria-pressed="showPassword"
            @click="showPassword = !showPassword"
          >
            {{ showPassword ? t('login.hide') : t('login.show') }}
          </button>
        </template>
      </FormField>
      <p class="forgot"><NuxtLink to="/recuperar">{{ t('login.forgot') }}</NuxtLink></p>
      <BaseButton type="submit" block :disabled="busy">{{ t('login.submit') }}</BaseButton>
    </form>
    <template #note>{{ t('login.note') }}</template>
  </AuthBox>
</template>

<style scoped>
.show {
  min-width: 84px;
  border: 0;
  background: transparent;
  color: var(--color-crimson);
  font-family: var(--font-title);
  font-size: 11px;
  letter-spacing: 0.14em;
  text-transform: uppercase;
  cursor: pointer;
}
.forgot {
  text-align: right;
  margin-bottom: 22px;
  font-size: 15px;
  color: var(--color-crimson-accent);
}
</style>
