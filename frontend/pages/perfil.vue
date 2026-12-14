<script setup lang="ts">
import type { Me } from '~/composables/useAuth'

const { t } = useI18n()
const api = useApi()
const { me, signOut } = useAuth()

const form = reactive({
  first_name: me.value?.first_name ?? '',
  last_name: me.value?.last_name ?? '',
  phone: me.value?.phone ?? '',
  joined_at: me.value?.joined_at ?? '',
  emergency_contact_name: me.value?.emergency_contact_name ?? '',
  emergency_contact_phone: me.value?.emergency_contact_phone ?? '',
})
const status = ref<'idle' | 'saved' | 'error'>('idle')

const fullName = computed(() => `${me.value?.first_name ?? ''} ${me.value?.last_name ?? ''}`.trim())
const sinceYear = computed(() => me.value?.joined_at?.slice(0, 4))

async function patch(body: Record<string, unknown>) {
  try {
    me.value = await api<Me>('/me', { method: 'PATCH', body })
    status.value = 'saved'
  } catch {
    status.value = 'error'
  }
}

const save = () =>
  patch({
    ...form,
    // Empty optional fields are stored as null
    phone: form.phone || null,
    joined_at: form.joined_at || null,
    emergency_contact_name: form.emergency_contact_name || null,
    emergency_contact_phone: form.emergency_contact_phone || null,
  })

const notifications = [
  { key: 'notify_bolos', label: 'profile.notifyBolos' },
  { key: 'notify_meetings', label: 'profile.notifyMeetings' },
  { key: 'notify_rehearsals', label: 'profile.notifyRehearsals' },
] as const

async function logout() {
  await signOut()
  await navigateTo('/login')
}
</script>

<template>
  <div v-if="me">
    <SectionHeader :kicker="t('nav.profile')" :title="fullName" />
    <div class="container page">
      <div class="who">
        <UserAvatar :name="fullName" />
        <div>
          <StatusTag>{{ t(`memberType.${me.member_type}`) }}</StatusTag>
          <p v-if="sinceYear" class="since">{{ t('profile.since', { year: sinceYear }) }}</p>
        </div>
      </div>

      <h2>{{ t('profile.details') }}</h2>
      <BaseCard>
        <form @submit.prevent="save">
          <FormField id="first_name" v-model="form.first_name" :label="t('profile.firstName')" required />
          <FormField id="last_name" v-model="form.last_name" :label="t('profile.lastName')" required />
          <FormField id="phone" v-model="form.phone" type="tel" :label="t('profile.phone')" />
          <FormField
            id="email"
            :model-value="me.email"
            type="email"
            :label="t('profile.email')"
            :hint="t('profile.emailHint')"
            disabled
          />
          <FormField id="joined_at" v-model="form.joined_at" type="date" :label="t('profile.joinedAt')" />
          <FormField
            id="ec_name"
            v-model="form.emergency_contact_name"
            :label="t('profile.emergencyName')"
          />
          <FormField
            id="ec_phone"
            v-model="form.emergency_contact_phone"
            type="tel"
            :label="t('profile.emergencyPhone')"
          />
          <BaseButton type="submit">{{ t('common.save') }}</BaseButton>
          <p v-if="status === 'saved'" role="status">{{ t('profile.saved') }}</p>
          <p v-if="status === 'error'" role="alert">{{ t('common.error') }}</p>
        </form>
      </BaseCard>

      <h2>{{ t('profile.notifications') }}</h2>
      <BaseCard>
        <div v-for="n in notifications" :key="n.key">
          <BaseToggle
            :model-value="me[n.key]"
            :label="t(n.label)"
            @update:model-value="patch({ [n.key]: $event })"
          />
        </div>
      </BaseCard>

      <p class="logout"><BaseButton variant="ghost" @click="logout">{{ t('profile.logout') }}</BaseButton></p>
    </div>
  </div>
</template>

<style scoped>
.page {
  padding-top: var(--space-4);
  padding-bottom: var(--space-5);
  max-width: 720px;
}
.who {
  display: flex;
  align-items: center;
  gap: var(--space-3);
}
.since {
  margin: var(--space-1) 0 0;
  font-style: italic;
}
.logout {
  margin-top: var(--space-4);
}
</style>
