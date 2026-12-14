<script setup lang="ts">
interface AdminUser {
  id: string
  email: string
  first_name: string
  last_name: string
  phone: string | null
  member_type: 'titular' | 'supporter'
  role: 'normal' | 'admin'
  is_active: boolean
}

const { t } = useI18n()
const api = useApi()
const { me } = useAuth()

const users = ref<AdminUser[]>([])
const loading = ref(true)
const failed = ref(false)
const inviteOpen = ref(false)
const inviteError = ref('')
const invite = reactive({ email: '', first_name: '', last_name: '', member_type: 'titular' })

const typeOptions = computed(() => [
  { value: 'titular', label: t('memberType.titular') },
  { value: 'supporter', label: t('memberType.supporter') },
])

async function load() {
  loading.value = true
  try {
    users.value = await api<AdminUser[]>('/users')
    failed.value = false
  } catch {
    failed.value = true
  } finally {
    loading.value = false
  }
}

async function update(user: AdminUser, body: Record<string, unknown>) {
  try {
    const updated = await api<AdminUser>(`/users/${user.id}`, { method: 'PATCH', body })
    Object.assign(user, updated)
    failed.value = false
  } catch {
    failed.value = true
  }
}

async function sendInvite() {
  inviteError.value = ''
  try {
    await api('/users', { method: 'POST', body: { ...invite } })
    inviteOpen.value = false
    Object.assign(invite, { email: '', first_name: '', last_name: '', member_type: 'titular' })
    await load()
  } catch (e: any) {
    inviteError.value = e?.statusCode === 409 ? t('users.duplicate') : t('users.inviteError')
  }
}

onMounted(load)
</script>

<template>
  <div>
    <SectionHeader :kicker="t('users.kicker')" :title="t('users.title')" :lead="t('users.lead')" />
    <section class="sec">
      <div class="wrap">
        <div class="num">{{ t('users.list') }}</div>
        <h2 class="title-section">{{ t('users.heading') }}</h2>
        <p class="invite"><BaseButton variant="fire" @click="inviteOpen = true">{{ t('users.invite') }}</BaseButton></p>

        <p v-if="failed" role="alert">{{ t('common.error') }}</p>
        <p v-else-if="loading" role="status">{{ t('common.loading') }}</p>
        <ul class="list">
          <li v-for="u in users" :key="u.id">
            <BaseCard>
              <div class="head">
                <UserAvatar :name="`${u.first_name} ${u.last_name}`" size="sm" />
                <div class="head__text">
                  <h3 class="title-s">{{ u.first_name }} {{ u.last_name }}</h3>
                  <div class="meta">{{ u.email }}<span v-if="u.phone"> · {{ u.phone }}</span></div>
                </div>
                <StatusTag :tone="u.is_active ? 'ok' : 'muted'">
                  {{ u.is_active ? t('users.active') : t('users.inactive') }}
                </StatusTag>
              </div>
              <div class="controls">
                <BaseSelect
                  :id="`type-${u.id}`"
                  :label="t('users.type')"
                  :model-value="u.member_type"
                  :options="typeOptions"
                  @update:model-value="update(u, { member_type: $event })"
                />
                <BaseToggle
                  :model-value="u.role === 'admin'"
                  :label="t('users.admin')"
                  :disabled="u.id === me?.id"
                  @update:model-value="update(u, { role: $event ? 'admin' : 'normal' })"
                />
                <BaseButton
                  v-if="u.id !== me?.id"
                  variant="ghost"
                  size="sm"
                  @click="update(u, { is_active: !u.is_active })"
                >
                  {{ u.is_active ? t('users.deactivate') : t('users.reactivate') }}
                </BaseButton>
              </div>
            </BaseCard>
          </li>
        </ul>
      </div>
    </section>

    <BaseModal
      :open="inviteOpen"
      :title="t('users.invite')"
      :close-label="t('common.close')"
      @close="inviteOpen = false"
    >
      <form @submit.prevent="sendInvite">
        <FormField id="inv-email" v-model="invite.email" type="email" :label="t('login.email')" required />
        <FormField id="inv-first" v-model="invite.first_name" :label="t('profile.firstName')" required />
        <FormField id="inv-last" v-model="invite.last_name" :label="t('profile.lastName')" required />
        <BaseSelect id="inv-type" v-model="invite.member_type" :label="t('users.type')" :options="typeOptions" />
        <p v-if="inviteError" role="alert">{{ inviteError }}</p>
        <p class="send"><BaseButton type="submit" block>{{ t('users.sendInvite') }}</BaseButton></p>
      </form>
    </BaseModal>
  </div>
</template>

<style scoped>
.invite {
  margin-bottom: 24px;
}
.list {
  display: grid;
  gap: 0;
}
.head {
  display: flex;
  align-items: center;
  gap: 16px;
}
.head__text {
  flex: 1;
  min-width: 0;
}
.head__text .title-s {
  margin-bottom: 2px;
  font-size: 18px;
}
.meta {
  font-size: 15px;
  color: var(--color-muted);
  word-break: break-all;
}
.controls {
  display: flex;
  flex-wrap: wrap;
  gap: 16px 24px;
  align-items: flex-end;
  margin-top: 16px;
  padding-top: 16px;
  border-top: 1px solid var(--color-line);
}
.send {
  margin-top: 16px;
}
</style>
