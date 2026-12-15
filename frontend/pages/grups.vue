<script setup lang="ts">
interface GroupSummary {
  id: string
  slug: string
  name: string
  description: string
  visibility: 'open' | 'private'
  has_directors: boolean
  member_count: number
  director_count: number
}
interface GroupMember {
  id: string
  first_name: string
  last_name: string
  member_type: 'titular' | 'supporter'
  is_director: boolean
}
interface GroupDetail extends GroupSummary {
  max_directors: number
  members: GroupMember[]
}
interface Person {
  id: string
  first_name: string
  last_name: string
}

const { t } = useI18n()
const api = useApi()
const { isAdmin } = useAuth()

// Only the junta manages groups (the API enforces it too)
if (!isAdmin.value) await navigateTo('/bolos')

const groups = ref<GroupSummary[]>([])
const selectedId = ref('')
const detail = ref<GroupDetail | null>(null)
const everyone = ref<Person[]>([])
const search = ref('')
const error = ref('')
const loading = ref(true)

const creating = ref(false)
const form = reactive({ name: '', visibility: 'private' as 'open' | 'private' })
const createError = ref('')

async function loadGroups(select?: string) {
  groups.value = await api<GroupSummary[]>('/groups')
  selectedId.value = select ?? selectedId.value ?? ''
  if (!groups.value.some((g) => g.id === selectedId.value)) selectedId.value = groups.value[0]?.id ?? ''
}

async function loadDetail() {
  detail.value = selectedId.value ? await api<GroupDetail>(`/groups/${selectedId.value}`) : null
}

onMounted(async () => {
  try {
    ;[everyone.value] = await Promise.all([api<Person[]>('/members'), loadGroups()])
    await loadDetail()
  } catch {
    error.value = t('common.error')
  } finally {
    loading.value = false
  }
})
watch(selectedId, loadDetail)

// Every change returns the fresh group, so the screen never drifts from the server
async function change(request: () => Promise<GroupDetail>, conflictKey?: string) {
  error.value = ''
  try {
    detail.value = await request()
    await loadGroups(detail.value.id)
  } catch (e: any) {
    error.value =
      e?.statusCode === 409 && conflictKey
        ? t(conflictKey, { max: detail.value?.max_directors })
        : t('common.error')
  }
}

const setVisibility = (isPrivate: boolean) =>
  change(() =>
    api<GroupDetail>(`/groups/${selectedId.value}`, {
      method: 'PATCH',
      body: { visibility: isPrivate ? 'private' : 'open' },
    }),
  )
const addMember = (id: string) =>
  change(() => api<GroupDetail>(`/groups/${selectedId.value}/members/${id}`, { method: 'PUT' }))
const removeMember = (id: string) =>
  change(() => api<GroupDetail>(`/groups/${selectedId.value}/members/${id}`, { method: 'DELETE' }))
const setDirector = (id: string, isDirector: boolean) =>
  change(
    () =>
      api<GroupDetail>(`/groups/${selectedId.value}/members/${id}`, {
        method: 'PATCH',
        body: { is_director: isDirector },
      }),
    'groups.errorDirectors',
  )

async function createGroup() {
  createError.value = ''
  if (!form.name.trim()) {
    createError.value = t('groups.errorNameEmpty')
    return
  }
  try {
    const created = await api<GroupDetail>('/groups', {
      method: 'POST',
      body: { name: form.name, visibility: form.visibility },
    })
    Object.assign(form, { name: '', visibility: 'private' })
    creating.value = false
    await loadGroups(created.id)
    selectedId.value = created.id
  } catch (e: any) {
    createError.value = e?.statusCode === 409 ? t('groups.errorName') : t('common.error')
  }
}

const tabs = computed(() => groups.value.map((g) => ({ key: g.id, label: g.name })))
const isPrivate = computed(() => detail.value?.visibility === 'private')
const directorsFull = computed(
  () => !!detail.value && detail.value.director_count >= detail.value.max_directors,
)
const fullName = (p: Person) => `${p.first_name} ${p.last_name}`
const addable = computed(() => {
  const inGroup = new Set(detail.value?.members.map((m) => m.id))
  const needle = search.value.trim().toLowerCase()
  return everyone.value.filter(
    (p) => !inGroup.has(p.id) && (!needle || fullName(p).toLowerCase().includes(needle)),
  )
})
const visibilityLabel = (g: GroupSummary) =>
  t(g.visibility === 'private' ? 'groups.visPrivate' : 'groups.visOpen')
</script>

<template>
  <div>
    <SectionHeader
      :kicker="t('groups.kicker')"
      :title="t('groups.title')"
      :mobile-title="t('groups.mobileTitle')"
      :subtitle="t('groups.mobileSubtitle')"
      :lead="t('groups.lead')"
    >
      <template #action>
        <button class="plus" type="button" :aria-label="t('groups.newGroup')" @click="creating = !creating">
          {{ creating ? '×' : '+' }}
        </button>
      </template>
    </SectionHeader>

    <section class="sec">
      <div class="wrap">
        <div class="note">
          <svg viewBox="0 0 24 24" aria-hidden="true"><rect x="5" y="11" width="14" height="9" /><path d="M8 11V8a4 4 0 0 1 8 0v3" /></svg>
          <div><b>{{ t('groups.note') }}</b> {{ t('groups.noteText') }}</div>
        </div>

        <p v-if="error" role="alert" class="alert">{{ error }}</p>

        <div class="cols">
          <div class="lft">
            <div class="num">{{ t('groups.list') }}</div>
            <!-- Desktop: list of groups; mobile: tabs, like the prototype -->
            <div class="glist">
              <button
                v-for="g in groups"
                :key="g.id"
                class="gb"
                :class="{ 'gb--on': g.id === selectedId }"
                type="button"
                @click="selectedId = g.id"
              >
                <b>{{ g.name }}</b>
                <span>{{ t('groups.members', { n: g.member_count }) }}</span>
                <StatusTag :tone="g.id === selectedId ? 'light' : g.visibility === 'open' ? 'ok' : 'default'">
                  {{ visibilityLabel(g) }}
                </StatusTag>
              </button>
            </div>
            <BaseTabs v-if="groups.length" v-model="selectedId" class="gtabs" :items="tabs" :label="t('groups.list')" />

            <BaseButton variant="ghost" block class="new-btn" @click="creating = !creating">
              {{ creating ? t('groups.closeNew') : t('groups.newGroup') }}
            </BaseButton>
            <BaseCard v-if="creating" class="new">
              <h3 class="title-s">{{ t('groups.newTitle') }}</h3>
              <form @submit.prevent="createGroup">
                <FormField id="group-name" v-model="form.name" :label="t('groups.name')" :placeholder="t('groups.namePlaceholder')" />
                <div class="label">{{ t('groups.whoSees') }}</div>
                <div class="radio" role="group" :aria-label="t('groups.whoSees')">
                  <button type="button" :class="{ on: form.visibility === 'private' }" @click="form.visibility = 'private'">
                    {{ t('groups.onlyGroup') }}
                  </button>
                  <button type="button" :class="{ on: form.visibility === 'open' }" @click="form.visibility = 'open'">
                    {{ t('groups.everybody') }}
                  </button>
                </div>
                <BaseButton type="submit" block>{{ t('groups.create') }}</BaseButton>
                <p v-if="createError" role="alert" class="note-italic">{{ createError }}</p>
              </form>
            </BaseCard>
          </div>

          <div class="rgt">
            <template v-if="detail">
              <BaseCard>
                <div class="num">{{ t('groups.selected') }}</div>
                <h2 class="title-section gname">{{ detail.name }}</h2>
                <p class="desc">{{ detail.description }}</p>
                <div class="visrow">
                  <StatusTag :tone="isPrivate ? 'default' : 'ok'">
                    {{ t(isPrivate ? 'groups.visPrivateLong' : 'groups.visOpenLong') }}
                  </StatusTag>
                  <BaseToggle :model-value="isPrivate" :label="t('groups.onlyGroup')" @update:model-value="setVisibility" />
                </div>
                <p v-if="detail.has_directors" class="directors">
                  {{ t('groups.directorsLine', { n: detail.director_count, max: detail.max_directors }) }}
                </p>
              </BaseCard>

              <BaseCard>
                <h3 class="title-s">
                  {{ t('groups.membersTitle') }} <span class="count">({{ detail.member_count }})</span>
                </h3>
                <p v-if="!detail.members.length" class="note-italic">{{ t('groups.empty') }}</p>
                <ul class="mem">
                  <li v-for="m in detail.members" :key="m.id">
                    <UserAvatar :name="`${m.first_name} ${m.last_name}`" size="sm" />
                    <span class="nm">{{ m.first_name }} {{ m.last_name }}</span>
                    <BaseToggle
                      v-if="detail.has_directors"
                      :model-value="m.is_director"
                      :label="t('groups.director')"
                      :disabled="!m.is_director && directorsFull"
                      @update:model-value="setDirector(m.id, $event)"
                    />
                    <BaseButton variant="ghost" size="sm" @click="removeMember(m.id)">{{ t('groups.remove') }}</BaseButton>
                  </li>
                </ul>
              </BaseCard>

              <BaseCard class="last">
                <h3 class="title-s">{{ t('groups.addTitle') }}</h3>
                <FormField id="member-search" v-model="search" type="search" :label="t('groups.search')" />
                <p v-if="!addable.length" class="note-italic">{{ t('groups.nobodyToAdd') }}</p>
                <div class="pills">
                  <button v-for="p in addable" :key="p.id" class="pill" type="button" @click="addMember(p.id)">
                    + {{ fullName(p) }}
                  </button>
                </div>
              </BaseCard>
            </template>
            <p v-else-if="!loading" class="note-italic">{{ t('groups.empty') }}</p>
          </div>
        </div>
      </div>
    </section>
  </div>
</template>

<style scoped>
.note {
  display: flex;
  gap: 12px;
  align-items: flex-start;
  padding: 14px 18px;
  margin-bottom: 26px;
  background: var(--color-card);
  border: 1px solid var(--color-ochre-dark);
}
.note svg {
  flex: none;
  width: 22px;
  height: 22px;
  margin-top: 2px;
  stroke: var(--color-crimson-accent);
  fill: none;
  stroke-width: 1.5;
}
.alert {
  margin-bottom: 16px;
  color: #a3410a;
}
.cols {
  display: flex;
  flex-wrap: wrap;
  gap: 32px;
  align-items: flex-start;
}
.lft {
  flex: 1 1 300px;
  min-width: 0;
}
.rgt {
  flex: 999 1 560px;
  min-width: 0;
}
.lft .num {
  margin-bottom: 12px;
}
.gb {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: 6px;
  width: 100%;
  padding: 18px 20px;
  margin-bottom: 12px;
  text-align: left;
  background: var(--color-card);
  border: var(--border);
  color: var(--color-ink);
  font-size: 17px;
  cursor: pointer;
}
.gb b {
  font-family: var(--font-title);
  font-weight: 600;
  font-size: 19px;
  letter-spacing: 0.05em;
}
.gb--on {
  background: var(--color-crimson);
  color: var(--color-ochre);
}
.gtabs {
  display: none;
}
.new-btn {
  margin-bottom: 14px;
}
.new {
  margin-top: 14px;
  padding: 20px;
}
.label {
  font-family: var(--font-title);
  font-size: 11.5px;
  letter-spacing: 0.18em;
  text-transform: uppercase;
  color: var(--color-crimson-accent);
  margin-bottom: 6px;
}
.radio {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin-bottom: 14px;
}
.radio button {
  flex: 1 1 150px;
  min-height: 48px;
  padding: 8px 12px;
  background: var(--color-card);
  border: var(--border);
  color: var(--color-crimson);
  font-family: var(--font-title);
  font-size: 11.5px;
  letter-spacing: 0.08em;
  text-transform: uppercase;
  cursor: pointer;
}
.radio button.on {
  background: var(--color-crimson);
  color: var(--color-ochre);
}
.gname {
  margin-bottom: 8px;
}
.desc {
  margin-bottom: 18px;
  font-style: italic;
  color: var(--color-ink-soft);
}
.visrow {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
  align-items: center;
  justify-content: space-between;
  padding: 12px 0;
  border-top: 1px solid var(--color-line);
  border-bottom: 1px solid var(--color-line);
}
.directors {
  margin-top: 14px;
  color: var(--color-ink-soft);
}
.count {
  font-weight: 400;
  color: var(--color-crimson-accent);
}
.mem li {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px 14px;
  padding: 10px 0;
  border-bottom: 1px solid var(--color-line);
}
.mem li:last-child {
  border-bottom: 0;
}
.nm {
  flex: 1 1 160px;
  font-weight: 600;
}
.pills {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin-top: 10px;
}
.pill {
  min-height: 44px;
  padding: 8px 14px;
  background: transparent;
  border: 1px dashed var(--color-crimson-accent);
  color: var(--color-crimson);
  font-size: 17px;
  cursor: pointer;
}
.pill:hover {
  background: var(--color-linen-dark);
}
.last {
  margin-bottom: 0;
}
.plus {
  width: 44px;
  height: 44px;
  display: grid;
  place-items: center;
  background: var(--color-crimson);
  border: 1px solid var(--color-fire);
  color: var(--color-ochre);
  font-family: var(--font-title);
  font-size: 26px;
  cursor: pointer;
}

@media (max-width: 767px) {
  .note {
    padding: 12px 14px;
    margin-bottom: 16px;
    font-size: 15.5px;
  }
  .cols {
    gap: 0;
  }
  .lft,
  .rgt {
    flex-basis: 100%;
  }
  .lft .num,
  .glist,
  .new-btn {
    display: none;
  }
  .gtabs {
    display: flex;
    margin-bottom: 16px;
  }
  .new {
    margin-top: 0;
    padding: 18px;
  }
}
</style>
