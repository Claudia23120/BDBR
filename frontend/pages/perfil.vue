<script setup lang="ts">
import type { Me } from '~/composables/useAuth'

const { t } = useI18n()
const api = useApi()
const { me, signOut } = useAuth()

const form = reactive({
  first_name: me.value?.first_name ?? '',
  last_name: me.value?.last_name ?? '',
  phone: me.value?.phone ?? '',
  dni: me.value?.dni ?? '',
  birth_date: me.value?.birth_date ?? '',
  joined_at: me.value?.joined_at ?? '',
  emergency_contact_name: me.value?.emergency_contact_name ?? '',
  emergency_contact_phone: me.value?.emergency_contact_phone ?? '',
})
const status = ref<'idle' | 'saved' | 'error'>('idle')
const dniError = computed(() =>
  form.dni.trim() && !isValidDni(form.dni) ? t('profile.dniInvalid') : undefined,
)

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

const save = () => {
  if (dniError.value) return
  return patch({
    ...form,
    // Empty optional fields are stored as null
    phone: form.phone || null,
    dni: form.dni.trim() ? cleanDni(form.dni) : null,
    birth_date: form.birth_date || null,
    joined_at: form.joined_at || null,
    emergency_contact_name: form.emergency_contact_name || null,
    emergency_contact_phone: form.emergency_contact_phone || null,
  })
}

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
    <SectionHeader
      :kicker="t('profile.kicker')"
      :title="t('profile.title')"
      :subtitle="t('app.tagline')"
      :lead="t('profile.lead')"
    />
    <section class="sec">
      <div class="wrap cols">
        <div class="left">
          <div class="id">
            <UserAvatar :name="fullName" size="lg" />
            <h2>{{ fullName }}</h2>
            <StatusTag tone="ok">{{ t(`memberType.${me.member_type}`) }}</StatusTag>
            <p v-if="sinceYear" class="since">{{ t('profile.since', { year: sinceYear }) }}</p>
          </div>
          <BaseButton variant="ghost" block class="logout" @click="logout">{{ t('profile.logout') }}</BaseButton>
        </div>

        <div class="right">
          <BaseCard>
            <div class="num">{{ t('profile.personal') }}</div>
            <h3 class="title-s">{{ t('profile.details') }}</h3>
            <form @submit.prevent="save">
              <div class="grid2">
                <FormField id="first_name" v-model="form.first_name" :label="t('profile.firstName')" required />
                <FormField id="last_name" v-model="form.last_name" :label="t('profile.lastName')" required />
                <FormField
                  id="dni"
                  v-model="form.dni"
                  :label="t('profile.dni')"
                  :placeholder="t('profile.dniPlaceholder')"
                  :error="dniError"
                />
                <FormField id="birth_date" v-model="form.birth_date" type="date" :label="t('profile.birthDate')" />
                <FormField
                  id="phone"
                  v-model="form.phone"
                  type="tel"
                  :label="t('profile.phone')"
                  :placeholder="t('profile.phonePlaceholder')"
                />
                <FormField
                  id="email"
                  :model-value="me.email"
                  type="email"
                  :label="t('profile.email')"
                  :hint="t('profile.emailHint')"
                  disabled
                />
                <FormField
                  id="joined_at"
                  v-model="form.joined_at"
                  type="date"
                  :label="t('profile.joinedAt')"
                />
              </div>
              <BaseToggle
                :model-value="me.show_birthday"
                :label="t('profile.showBirthday')"
                @update:model-value="patch({ show_birthday: $event })"
              />
              <p class="note-italic hint">{{ t('profile.showBirthdayHint') }}</p>
              <h4 class="sub-title">{{ t('profile.emergency') }}</h4>
              <div class="grid2">
                <FormField
                  id="ec_name"
                  v-model="form.emergency_contact_name"
                  :label="t('profile.emergencyName')"
                  :placeholder="t('profile.namePlaceholder')"
                />
                <FormField
                  id="ec_phone"
                  v-model="form.emergency_contact_phone"
                  type="tel"
                  :label="t('profile.phone')"
                  :placeholder="t('profile.phonePlaceholder')"
                />
              </div>
              <div class="save">
                <BaseButton type="submit">{{ t('profile.save') }}</BaseButton>
                <span v-if="status === 'saved'" class="note-italic" role="status">{{ t('profile.saved') }}</span>
                <span v-if="status === 'error'" class="note-italic" role="alert">{{ t('common.error') }}</span>
              </div>
            </form>
          </BaseCard>

          <BaseCard>
            <div class="num">{{ t('profile.alerts') }}</div>
            <h3 class="title-s">{{ t('profile.notifications') }}</h3>
            <BaseToggle
              v-for="n in notifications"
              :key="n.key"
              row
              :model-value="me[n.key]"
              :label="t(n.label)"
              @update:model-value="patch({ [n.key]: $event })"
            />
          </BaseCard>
        </div>
      </div>
    </section>
  </div>
</template>

<style scoped>
.cols {
  display: flex;
  flex-wrap: wrap;
  gap: 36px;
  align-items: flex-start;
}
.left {
  flex: 1 1 300px;
  min-width: 0;
}
.right {
  flex: 999 1 560px;
  min-width: 0;
}
.id {
  display: flex;
  flex-direction: column;
  align-items: center;
  text-align: center;
  gap: 8px;
  padding: 32px 26px;
  margin-bottom: 24px;
  background: var(--color-card);
  border: var(--border);
}
.id h2 {
  font-size: 26px;
  letter-spacing: 0.05em;
  color: var(--color-crimson);
}
.since {
  font-style: italic;
  color: var(--color-ink-soft);
}
.hint {
  font-size: 15px;
}
.grid2 {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 0 18px;
}
.save {
  display: flex;
  flex-wrap: wrap;
  gap: 14px;
  align-items: center;
  margin-top: 22px;
}
@media (max-width: 767px) {
  .cols {
    /* every block already carries its own bottom margin */
    gap: 0;
  }
  .id {
    padding: 22px 18px;
    margin-bottom: 16px;
  }
  .grid2 {
    grid-template-columns: minmax(0, 1fr);
  }
  /* Identity card first, then the forms, "Surt" last (as in the prototype) */
  .left,
  .right {
    display: contents;
  }
  .id,
  .right > *,
  .logout {
    flex: 0 0 100%;
  }
  .id {
    order: -1;
  }
  .logout {
    order: 1;
  }
}
</style>
