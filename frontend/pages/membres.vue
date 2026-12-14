<script setup lang="ts">
interface Member {
  id: string
  first_name: string
  last_name: string
  member_type: 'titular' | 'supporter'
  position: string | null
  joined_at: string | null
}

const { t } = useI18n()
const api = useApi()

const q = ref('')
const type = ref('all')
const tabs = computed(() => [
  { key: 'all', label: t('members.all') },
  { key: 'titular', label: t('members.titulars') },
  { key: 'supporter', label: t('members.supporters') },
])

const members = ref<Member[]>([])
const loading = ref(true)
const failed = ref(false)

async function load() {
  loading.value = true
  failed.value = false
  try {
    members.value = await api<Member[]>('/members', {
      query: { q: q.value || undefined, member_type: type.value === 'all' ? undefined : type.value },
    })
  } catch {
    failed.value = true
  } finally {
    loading.value = false
  }
}

let timer: ReturnType<typeof setTimeout>
watch(q, () => {
  clearTimeout(timer)
  timer = setTimeout(load, 250)
})
watch(type, load)
onMounted(load)
</script>

<template>
  <div>
    <SectionHeader :kicker="t('app.name')" :title="t('members.title')" :lead="t('members.lead')" />
    <div class="container page">
      <FormField id="search" v-model="q" type="search" :label="t('members.search')" />
      <BaseTabs v-model="type" :items="tabs" :label="t('members.filter')" />

      <p v-if="loading" role="status">{{ t('common.loading') }}</p>
      <p v-else-if="failed" role="alert">{{ t('common.error') }}</p>
      <p v-else-if="!members.length">{{ t('members.empty') }}</p>
      <ul v-else class="list">
        <li v-for="m in members" :key="m.id">
          <BaseCard class="member">
            <UserAvatar :name="`${m.first_name} ${m.last_name}`" />
            <div>
              <strong>{{ m.first_name }} {{ m.last_name }}</strong>
              <div class="meta">
                <StatusTag>{{ t(`memberType.${m.member_type}`) }}</StatusTag>
                <span v-if="m.position">{{ m.position }}</span>
                <span v-if="m.joined_at">{{ t('members.since', { year: m.joined_at.slice(0, 4) }) }}</span>
              </div>
            </div>
          </BaseCard>
        </li>
      </ul>
    </div>
  </div>
</template>

<style scoped>
.page {
  padding-top: var(--space-4);
  padding-bottom: var(--space-5);
}
.list {
  list-style: none;
  padding: 0;
  display: grid;
  gap: var(--space-3);
  margin-top: var(--space-4);
}
.member {
  display: flex;
  align-items: center;
  gap: var(--space-3);
}
.meta {
  display: flex;
  flex-wrap: wrap;
  gap: var(--space-3);
  align-items: center;
  font-size: 0.95rem;
}
</style>
