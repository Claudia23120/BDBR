<script setup lang="ts">
const props = defineProps<{ open: boolean }>()
const emit = defineEmits<{ close: []; created: [] }>()

const { t } = useI18n()
const api = useApi()

const form = reactive({ email: '', first_name: '', last_name: '', member_type: 'titular' })
const error = ref('')
const busy = ref(false)

const typeOptions = computed(() => [
  { value: 'titular', label: t('memberType.titular') },
  { value: 'supporter', label: t('memberType.supporter') },
])

watch(
  () => props.open,
  (isOpen) => {
    if (isOpen) error.value = ''
  },
)

async function submit() {
  error.value = ''
  busy.value = true
  try {
    await api('/users', { method: 'POST', body: { ...form } })
    Object.assign(form, { email: '', first_name: '', last_name: '', member_type: 'titular' })
    emit('created')
    emit('close')
  } catch (e: any) {
    error.value = e?.statusCode === 409 ? t('users.duplicate') : t('users.inviteError')
  } finally {
    busy.value = false
  }
}
</script>

<template>
  <BaseModal :open="open" :title="t('users.invite')" :close-label="t('common.close')" @close="emit('close')">
    <form @submit.prevent="submit">
      <FormField id="inv-email" v-model="form.email" type="email" :label="t('login.email')" required />
      <FormField id="inv-first" v-model="form.first_name" :label="t('profile.firstName')" required />
      <FormField id="inv-last" v-model="form.last_name" :label="t('profile.lastName')" required />
      <BaseSelect id="inv-type" v-model="form.member_type" :label="t('users.type')" :options="typeOptions" />
      <p v-if="error" role="alert">{{ error }}</p>
      <p class="send"><BaseButton type="submit" block :disabled="busy">{{ t('users.sendInvite') }}</BaseButton></p>
    </form>
  </BaseModal>
</template>

<style scoped>
.send {
  margin-top: 16px;
}
</style>
