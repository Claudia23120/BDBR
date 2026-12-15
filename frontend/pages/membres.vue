<script setup lang="ts">
import type { AdminUser } from '~/components/domain/ManageMemberModal.vue'

interface Member {
  id: string
  first_name: string
  last_name: string
  member_type: 'titular' | 'supporter'
  position: string | null
  joined_at: string | null
  is_active?: boolean
}

const { t } = useI18n()
const api = useApi()
const { isAdmin, me } = useAuth()
const inviteOpen = ref(false)
const managing = ref<AdminUser | null>(null)
const showInactive = ref(false)
const all = ref<(Member & Partial<AdminUser>)[]>([])

const q = ref('')
const type = ref('all')
const tabs = computed(() => [
  { key: 'all', label: t('members.all') },
  { key: 'titular', label: t('members.titulars') },
  { key: 'supporter', label: t('members.supporters') },
])

const loading = ref(true)
const failed = ref(false)

async function load() {
  loading.value = true
  failed.value = false
  try {
    // Admins get the full records (and inactive members) from /users and filter here.
    all.value = isAdmin.value
      ? await api<AdminUser[]>('/users')
      : await api<Member[]>('/members', {
          query: { q: q.value || undefined, member_type: type.value === 'all' ? undefined : type.value },
        })
  } catch {
    failed.value = true
  } finally {
    loading.value = false
  }
}

const members = computed(() => {
  if (!isAdmin.value) return all.value
  const needle = q.value.trim().toLowerCase()
  return all.value.filter(
    (m) =>
      (showInactive.value || m.is_active !== false) &&
      (type.value === 'all' || m.member_type === type.value) &&
      (!needle || `${m.first_name} ${m.last_name}`.toLowerCase().includes(needle)),
  )
})

function onUpdated(user: AdminUser) {
  const i = all.value.findIndex((m) => m.id === user.id)
  if (i >= 0) all.value[i] = user
  managing.value = user
}

let timer: ReturnType<typeof setTimeout>
// Non-admins filter on the server; admins filter locally
watch(q, () => {
  if (isAdmin.value) return
  clearTimeout(timer)
  timer = setTimeout(load, 250)
})
watch(type, () => !isAdmin.value && load())
onMounted(load)
</script>

<template>
  <div>
    <SectionHeader
      :kicker="t('members.kicker')"
      :title="t('members.title')"
      :subtitle="t('members.mobileSubtitle', { n: members.length })"
      :lead="t('members.lead')"
    />
    <section class="sec">
      <div class="wrap">
        <div class="num">{{ t('members.list') }}</div>
        <div class="title-row">
          <h2 class="title-section">{{ t('members.heading') }}</h2>
          <BaseButton v-if="isAdmin" variant="fire" @click="inviteOpen = true">
            {{ t('members.create') }}
          </BaseButton>
        </div>

        <div class="bar">
          <BaseTabs v-model="type" :items="tabs" :label="t('members.filter')" />
          <div class="search">
            <FormField
              id="search"
              v-model="q"
              type="search"
              :label="t('members.search')"
              :placeholder="t('members.searchPlaceholder')"
            />
          </div>
        </div>

        <BaseToggle v-if="isAdmin" v-model="showInactive" :label="t('users.showInactive')" />
        <p v-if="failed" role="alert">{{ t('common.error') }}</p>
        <div v-else-if="loading" role="status" aria-busy="true">
          <span class="visually-hidden">{{ t('common.loading') }}</span>
          <ul class="grid">
            <li v-for="n in 6" :key="n"><MemberCardSkeleton /></li>
          </ul>
        </div>
        <p v-else-if="!members.length" class="empty">{{ t('members.empty') }}</p>
        <ul v-else class="grid">
          <li v-for="m in members" :key="m.id">
            <MemberCard
              :name="`${m.first_name} ${m.last_name}`"
              :type="m.member_type"
              :position="m.position"
              :joined-at="m.joined_at"
              :inactive="m.is_active === false"
            >
              <template v-if="isAdmin" #actions>
                <BaseButton variant="ghost" size="sm" @click="managing = m as AdminUser">
                  {{ t('users.manage') }}
                </BaseButton>
              </template>
            </MemberCard>
          </li>
        </ul>
      </div>
    </section>
    <InviteMemberModal :open="inviteOpen" @close="inviteOpen = false" @created="load" />
    <ManageMemberModal :user="managing" :self-id="me?.id" @close="managing = null" @updated="onUpdated" />
  </div>
</template>

<style scoped>
.title-row {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 12px 20px;
  margin-bottom: 24px;
}
.title-row .title-section {
  margin: 12px 0 0;
}
.bar {
  display: flex;
  flex-wrap: wrap;
  gap: 14px 20px;
  align-items: flex-end;
  justify-content: space-between;
  margin-bottom: 30px;
}
.search {
  flex: 1 1 240px;
  max-width: 360px;
}
.search :deep(.field) {
  margin-bottom: 0;
}
.grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 18px;
}
.grid > li {
  display: flex;
}
.grid > li > :deep(*) {
  flex: 1;
  min-width: 0;
}
.empty {
  padding: 40px;
  text-align: center;
  font-style: italic;
  border: 1px dashed var(--color-crimson-accent);
}
@media (max-width: 980px) {
  .grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}
@media (max-width: 767px) {
  .grid {
    grid-template-columns: minmax(0, 1fr);
    gap: 10px;
  }
  .bar {
    flex-direction: column-reverse;
    align-items: stretch;
    margin-bottom: 16px;
  }
  .search {
    /* In a column the flex-basis would become a 240px height: size it by content */
    flex: none;
    max-width: none;
  }
}
</style>
