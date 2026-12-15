<script setup lang="ts">
import type { AttendanceRow } from '~/types/music'

// "Membres i assistència". Directors also see and set the private "bon nivell" mark;
// the rest of the junta only gets the attendance counters.
const props = defineProps<{ director: boolean }>()
const { t } = useI18n()
const api = useApi()

const rows = ref<AttendanceRow[]>([])
const filter = ref('all')
const loading = ref(true)
const failed = ref(false)

onMounted(async () => {
  try {
    rows.value = await api<AttendanceRow[]>(props.director ? '/music/members' : '/music/attendance')
  } catch {
    failed.value = true
  } finally {
    loading.value = false
  }
})

const below = computed(() => rows.value.filter((r) => r.below_minimum))
const good = computed(() => rows.value.filter((r) => r.good_level))
const tabs = computed(() => [
  { key: 'all', label: t('members.all') },
  { key: 'below', label: t('music.belowMinimum', { n: below.value.length }) },
  ...(props.director ? [{ key: 'good', label: t('music.goodLevel', { n: good.value.length }) }] : []),
])
const shown = computed(() =>
  filter.value === 'below' ? below.value : filter.value === 'good' ? good.value : rows.value,
)
const sections = computed(() => [
  { key: 'titular', title: t('members.titulars'), rows: shown.value.filter((r) => r.member_type === 'titular') },
  { key: 'supporter', title: t('members.supporters'), rows: shown.value.filter((r) => r.member_type === 'supporter') },
])

async function setGoodLevel(row: AttendanceRow, value: boolean) {
  try {
    const updated = await api<AttendanceRow>(`/music/members/${row.id}`, {
      method: 'PATCH',
      body: { good_level: value },
    })
    Object.assign(row, updated)
  } catch {
    failed.value = true
  }
}
const detail = (r: AttendanceRow) =>
  `${t('music.rehearsalsCount', { n: r.rehearsals_attended })}${props.director && r.has_priority ? ` · ${t('music.priority')}` : ''}`
const year = new Date().getFullYear()
</script>

<template>
  <div>
    <div class="note">
      <svg viewBox="0 0 24 24" aria-hidden="true"><rect x="5" y="11" width="14" height="9" /><path d="M8 11V8a4 4 0 0 1 8 0v3" /></svg>
      <div>
        <b>{{ t(director ? 'music.privateNote' : 'music.juntaNote') }}</b>
        {{ t(director ? 'music.privateNoteText' : 'music.juntaNoteText') }}
      </div>
    </div>
    <div class="num">{{ t('music.membersKicker', { year }) }}</div>
    <h2 class="title-section">{{ t('music.membersTitle') }}</h2>
    <p class="note-italic min">{{ t('music.minimumLine', { n: 3 }) }}</p>

    <BaseTabs v-model="filter" :items="tabs" :label="t('members.filter')" class="filters" />

    <p v-if="failed" role="alert">{{ t('common.error') }}</p>
    <div v-else-if="loading" role="status">
      <SkeletonBlock height="56px" class="sk" />
      <SkeletonBlock height="56px" class="sk" />
      <SkeletonBlock height="56px" class="sk" />
    </div>
    <template v-else>
      <p v-if="!shown.length" class="empty">{{ t('music.noMembers') }}</p>
      <section v-for="section in sections" v-show="section.rows.length" :key="section.key" class="section">
        <h3 class="title-s">{{ section.title }}</h3>
        <div class="mlist">
          <div v-for="r in section.rows" :key="r.id" class="mrow">
            <div class="mn">
              <b>{{ r.first_name }} {{ r.last_name }}</b>
              <small>{{ detail(r) }}</small>
            </div>
            <StatusTag :tone="r.below_minimum ? 'default' : 'ok'" class="chip">
              {{ t(r.below_minimum ? 'music.belowMin' : 'music.minDone') }}
            </StatusTag>
            <BaseToggle
              v-if="director"
              :model-value="!!r.good_level"
              :label="t('music.goodLevelLabel')"
              @update:model-value="setGoodLevel(r, $event)"
            />
          </div>
        </div>
      </section>
    </template>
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
.min {
  margin: -8px 0 18px;
}
.filters {
  margin-bottom: 26px;
}
.section {
  margin-bottom: 26px;
}
.mlist {
  background: var(--color-card);
  border: var(--border);
}
.mrow {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 10px 22px;
  padding: 14px 20px;
  border-bottom: 1px solid var(--color-line);
}
.mrow:last-child {
  border-bottom: 0;
}
.mn {
  flex: 1 1 200px;
}
.mn b {
  display: block;
  font-weight: 600;
}
.mn small {
  font-size: 15px;
  color: var(--color-muted);
}
.chip {
  flex: 0 0 150px;
}
.sk {
  margin-bottom: 10px;
}
.empty {
  padding: 40px;
  text-align: center;
  font-style: italic;
  border: 1px dashed var(--color-crimson-accent);
}
@media (max-width: 767px) {
  .note {
    padding: 12px 14px;
    margin-bottom: 16px;
    font-size: 15.5px;
  }
  .mrow {
    padding: 12px 14px;
  }
  .chip {
    flex: 1 1 140px;
  }
}
</style>
