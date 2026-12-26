<script setup lang="ts">
import type { Route } from '~/types/route'
import { formatDistance, toLeafletLine } from '../../utils/route'

// The route block of a bolo's page. Everybody sees the map; only admins get the buttons.
const props = defineProps<{ eventId: string }>()
const { t } = useI18n()
const { isAdmin } = useAuth()
const routeApi = useRouteApi()

const route = ref<Route | null>(null)
const loading = ref(true)
const editing = ref(false)
const confirmDelete = ref(false)
const failed = ref(false)

async function load() {
  loading.value = true
  try {
    route.value = await routeApi.load(props.eventId)
  } catch {
    route.value = null // the rest of the page keeps working without the map
  } finally {
    loading.value = false
  }
}
onMounted(load)

function saved(updated: Route) {
  route.value = updated
  editing.value = false
}
async function remove() {
  failed.value = false
  try {
    await routeApi.remove(props.eventId)
    route.value = null
    confirmDelete.value = false
  } catch {
    failed.value = true
  }
}
const line = computed(() => toLeafletLine(route.value?.geojson))
</script>

<template>
  <div v-if="!loading && (route || isAdmin)" class="route">
    <div class="route__head">
      <div class="num">{{ t('route.title') }}</div>
      <div v-if="isAdmin && !editing" class="route__admin">
        <b>{{ t('route.adminOnly') }}</b>
        <BaseButton v-if="!route" variant="ghost" size="sm" @click="editing = true">{{ t('route.add') }}</BaseButton>
        <template v-else>
          <BaseButton variant="ghost" size="sm" @click="editing = true">{{ t('route.edit') }}</BaseButton>
          <BaseButton variant="ghost" size="sm" @click="confirmDelete = true">{{ t('route.delete') }}</BaseButton>
        </template>
      </div>
    </div>

    <RouteEditor v-if="isAdmin && editing" :event-id="eventId" :route="route" @saved="saved" @cancel="editing = false" />

    <template v-else-if="route">
      <RouteMap :label="t('route.mapLabel')" :line="line" :points="route.points" :start="route.start" :end="route.end" />
      <div class="route__foot">
        <RouteLegend :points="route.points" />
        <span class="route__dist">{{ t('route.distance') }}: <b>{{ formatDistance(route.distance_m) }}</b> {{ t('route.walking') }}</span>
      </div>
      <ul v-if="route.points.some((p) => p.name)" class="route__names">
        <li v-for="(p, i) in route.points.filter((x) => x.name)" :key="i">
          <RoutePointBadge :kind="p.kind" :size="18" />
          {{ p.name }}
        </li>
      </ul>
    </template>
    <p v-if="failed" role="alert" class="route__err">{{ t('common.error') }}</p>

    <BaseModal :open="confirmDelete" :title="t('route.deleteTitle')" :close-label="t('common.close')" @close="confirmDelete = false">
      <p>{{ t('route.deleteText') }}</p>
      <p class="route__modal">
        <BaseButton variant="ghost" @click="confirmDelete = false">{{ t('common.cancel') }}</BaseButton>
        <BaseButton @click="remove">{{ t('route.deleteConfirm') }}</BaseButton>
      </p>
    </BaseModal>
  </div>
</template>

<style scoped>
.route {
  display: grid;
  gap: 14px;
}
.route__head,
.route__admin,
.route__foot {
  display: flex;
  flex-wrap: wrap;
  gap: 10px 16px;
  align-items: center;
  justify-content: space-between;
}
.route__admin b {
  font-size: 13px;
  color: var(--color-crimson-accent);
}
.route__dist b {
  color: var(--color-crimson-accent);
}
.route__names {
  display: grid;
  gap: 6px;
  margin: 0;
  padding: 0;
  list-style: none;
}
.route__names li {
  display: flex;
  align-items: center;
  gap: 10px;
}
.route__modal {
  display: flex;
  gap: 10px;
}
.route__err {
  color: #a3410a;
}
</style>
