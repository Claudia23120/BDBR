<script setup lang="ts">
import type { EventKind, EventSummary } from '~/types/events'

const { t } = useI18n()
const api = useApi()
const { isAdmin } = useAuth()

const kind = ref<EventKind>('bolo')
const when = ref<'upcoming' | 'past' | 'all'>('upcoming')
const events = ref<EventSummary[]>([])
const loading = ref(true)
const failed = ref(false)

const kindTabs = computed(() => [
  { key: 'bolo', label: t('events.bolos') },
  { key: 'meeting', label: t('events.meetings') },
])
const whenTabs = computed(() => [
  { key: 'upcoming', label: t('events.upcoming') },
  { key: 'past', label: t('events.pastTab') },
  { key: 'all', label: t('events.all') },
])

async function load() {
  loading.value = true
  failed.value = false
  try {
    events.value = await api<EventSummary[]>('/events', {
      query: { kind: kind.value, when: when.value },
    })
  } catch {
    failed.value = true
  } finally {
    loading.value = false
  }
}

watch([kind, when], load)
onMounted(load)

const year = new Date().getFullYear()
</script>

<template>
  <div>
    <SectionHeader
      :kicker="t('events.kicker', { year })"
      :title="t('events.title')"
      :lead="t('events.lead')"
    >
      <template #action>
        <NuxtLink v-if="isAdmin" class="plus" to="/crea" :aria-label="t('events.create')">+</NuxtLink>
      </template>
    </SectionHeader>

    <section class="sec">
      <div class="wrap">
        <div class="num">{{ t('events.agenda') }}</div>
        <h2 class="title-section">
          {{ t(kind === 'bolo' ? 'events.listBolos' : 'events.listMeetings') }}
        </h2>

        <BaseTabs v-model="kind" class="kinds" :items="kindTabs" :label="t('events.kindLabel')" />
        <div class="toolbar">
          <BaseTabs v-model="when" :items="whenTabs" :label="t('events.filterLabel')" />
          <NuxtLink v-if="isAdmin" class="create" to="/crea">{{ t('events.create') }}</NuxtLink>
        </div>

        <p v-if="failed" role="alert">{{ t('common.error') }}</p>
        <template v-else-if="loading">
          <EventCardSkeleton v-for="n in 3" :key="n" />
        </template>
        <p v-else-if="!events.length" class="empty">
          {{ t(kind === 'bolo' ? 'events.emptyBolos' : 'events.emptyMeetings') }}
        </p>
        <EventCard v-for="event in events" :key="event.id" :event="event" />
      </div>
    </section>
  </div>
</template>

<style scoped>
.kinds {
  margin-bottom: 18px;
}
.toolbar {
  display: flex;
  flex-wrap: wrap;
  gap: 12px 16px;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 26px;
}
.create {
  display: inline-flex;
  align-items: center;
  min-height: var(--tap-size);
  padding: 11px 22px;
  border: 1px solid var(--color-fire);
  background: var(--color-crimson);
  color: var(--color-ochre);
  font-family: var(--font-title);
  font-size: 13px;
  letter-spacing: 0.14em;
  text-transform: uppercase;
  text-decoration: none;
}
.create:hover {
  background: var(--color-crimson-accent);
}
.empty {
  padding: 40px;
  text-align: center;
  font-style: italic;
  border: 1px dashed var(--color-crimson-accent);
  color: var(--color-ink-soft);
}
.plus {
  display: grid;
  place-items: center;
  width: 44px;
  height: 44px;
  background: var(--color-crimson);
  border: 1px solid var(--color-fire);
  color: var(--color-ochre);
  font-family: var(--font-title);
  font-size: 26px;
  text-decoration: none;
}
@media (max-width: 767px) {
  .create {
    display: none;
  }
  .toolbar {
    margin-bottom: 14px;
  }
  .kinds {
    margin-bottom: 12px;
  }
}
</style>
