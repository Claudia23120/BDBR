<script setup lang="ts">
export interface AdminUser {
  id: string
  email: string
  first_name: string
  last_name: string
  phone: string | null
  dni: string | null
  birth_date: string | null
  member_type: 'titular' | 'supporter'
  role: 'normal' | 'admin'
  position: string | null
  joined_at: string | null
  emergency_contact_name: string | null
  emergency_contact_phone: string | null
  is_active: boolean
}

const props = defineProps<{ user: AdminUser | null; selfId?: string }>()
const emit = defineEmits<{ close: []; updated: [user: AdminUser] }>()

const { t } = useI18n()
const api = useApi()
const failed = ref(false)

const typeOptions = computed(() => [
  { value: 'titular', label: t('memberType.titular') },
  { value: 'supporter', label: t('memberType.supporter') },
])
const isSelf = computed(() => props.user?.id === props.selfId)

async function update(body: Record<string, unknown>) {
  if (!props.user) return
  failed.value = false
  try {
    emit('updated', await api<AdminUser>(`/users/${props.user.id}`, { method: 'PATCH', body }))
  } catch {
    failed.value = true
  }
}

watch(
  () => props.user,
  () => (failed.value = false),
)
</script>

<template>
  <BaseModal
    :open="!!user"
    :title="user ? `${user.first_name} ${user.last_name}` : ''"
    :close-label="t('common.close')"
    @close="emit('close')"
  >
    <template v-if="user">
      <dl class="info">
        <dt>{{ t('profile.email') }}</dt>
        <dd>{{ user.email }}</dd>
        <template v-if="user.dni">
          <dt>{{ t('profile.dni') }}</dt>
          <dd>{{ user.dni }}</dd>
        </template>
        <template v-if="user.birth_date">
          <dt>{{ t('profile.birthDate') }}</dt>
          <dd>{{ dayAndMonth(user.birth_date) }} {{ user.birth_date.slice(0, 4) }}</dd>
        </template>
        <template v-if="user.phone">
          <dt>{{ t('profile.phone') }}</dt>
          <dd>{{ user.phone }}</dd>
        </template>
        <template v-if="user.emergency_contact_name || user.emergency_contact_phone">
          <dt>{{ t('profile.emergency') }}</dt>
          <dd>{{ [user.emergency_contact_name, user.emergency_contact_phone].filter(Boolean).join(' · ') }}</dd>
        </template>
      </dl>

      <BaseSelect
        id="manage-type"
        :label="t('users.type')"
        :model-value="user.member_type"
        :options="typeOptions"
        @update:model-value="update({ member_type: $event })"
      />
      <BaseToggle
        row
        :model-value="user.role === 'admin'"
        :label="t('users.admin')"
        :disabled="isSelf"
        @update:model-value="update({ role: $event ? 'admin' : 'normal' })"
      />
      <p v-if="failed" role="alert">{{ t('common.error') }}</p>
      <p v-if="!isSelf" class="action">
        <BaseButton variant="ghost" block @click="update({ is_active: !user.is_active })">
          {{ user.is_active ? t('users.deactivate') : t('users.reactivate') }}
        </BaseButton>
      </p>
    </template>
  </BaseModal>
</template>

<style scoped>
.info {
  display: grid;
  grid-template-columns: max-content 1fr;
  gap: 4px 16px;
  margin: 0 0 20px;
  font-size: 16px;
}
.info dt {
  font-family: var(--font-title);
  font-size: 11px;
  letter-spacing: 0.16em;
  text-transform: uppercase;
  color: var(--color-crimson-accent);
  padding-top: 4px;
}
.info dd {
  margin: 0;
  word-break: break-word;
}
.action {
  margin-top: 16px;
}
</style>
