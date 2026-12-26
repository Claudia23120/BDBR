<script setup lang="ts">
import type {
  CrossingsResult,
  LatLng,
  LineString,
  Place,
  PointKind,
  Route,
  RoutePoint,
  Stop,
} from '~/types/route'

// Admin-only editor. Everything here is also checked by the backend and by RLS: hiding it from
// normal members is a convenience, not the protection.
const props = defineProps<{ eventId: string; route: Route | null }>()
const emit = defineEmits<{ saved: [route: Route]; cancel: [] }>()

const { t } = useI18n()
const routeApi = useRouteApi()
const mapRef = ref<{ fit: () => void }>()

type Mode = 'none' | 'start' | 'end' | 'waypoint' | PointKind
const city = ref(props.route?.city ?? DEFAULT_CITY)
const start = ref<Place | null>(props.route?.start ?? null)
const end = ref<Place | null>(props.route?.end ?? null)
const streets = ref<string[]>(props.route?.streets.length ? [...props.route.streets] : [''])
const stops = ref<Stop[]>(props.route?.waypoints.map((s) => ({ ...s })) ?? [])
const line = ref<LineString | null>(props.route?.geojson ?? null)
const distance = ref(props.route?.distance_m ?? 0)
const points = ref<RoutePoint[]>(props.route?.points.map((p) => ({ ...p })) ?? [])
const mode = ref<Mode>(props.route ? 'none' : 'start')
const selected = ref<number | null>(null)

const crossings = ref<CrossingsResult | null>(null)
const choices = ref<Record<number, LatLng>>({}) // pair index -> crossing picked by the admin
const stale = ref(false) // stops moved since the line was drawn
const busy = ref<'' | 'finding' | 'tracing' | 'saving'>('')
const errorKey = ref('')
const notice = ref('')

const modeItems = computed(() =>
  (['none', 'start', 'end', 'waypoint', ...POINT_KIND_LIST] as Mode[]).map((key) => ({
    key,
    label: t(`route.editor.mode.${key}`),
  })),
)
const filledStreets = computed(() => streets.value.map((s) => s.trim()).filter(Boolean))
const leafletLine = computed(() => toLeafletLine(line.value))
const manualStops = computed(() =>
  stops.value.map((s, index) => ({ s, index })).filter(({ s }) => s.kind === 'waypoint'),
)

/** The crossing to use for each pair, or null while the admin has still to choose / fix it */
const resolved = computed<(LatLng | null)[]>(() =>
  (crossings.value?.pairs ?? []).map((pair, i) => {
    if (pair.status === 'ok') return pair.options[0]
    if (pair.status === 'multiple') return choices.value[i] ?? null
    return null
  }),
)
const nextToChoose = computed(() =>
  crossings.value?.pairs.findIndex((p, i) => p.status === 'multiple' && !choices.value[i]) ?? -1,
)
const candidates = computed(() =>
  nextToChoose.value >= 0 ? crossings.value!.pairs[nextToChoose.value].options : [],
)
const crossingsReady = computed(
  () => !!crossings.value && resolved.value.every((r) => r !== null),
)
const canTraceFromStreets = computed(
  () => !!start.value && !!end.value && crossingsReady.value && busy.value === '',
)
const canSave = computed(
  () => !!start.value && !!end.value && !!line.value && !stale.value && busy.value === '',
)

function name(index: number): string {
  return crossings.value?.streets[index]?.name ?? streets.value[index] ?? ''
}

async function guard<T>(state: typeof busy.value, work: () => Promise<T>): Promise<T | undefined> {
  busy.value = state
  errorKey.value = ''
  notice.value = ''
  try {
    return await work()
  } catch (error) {
    errorKey.value = routeErrorKey(error)
  } finally {
    busy.value = ''
  }
}

// --- streets ---
const invalidate = () => {
  crossings.value = null
  choices.value = {}
}
const addStreet = () => streets.value.length < MAX_STREETS && streets.value.push('')
const removeStreet = (i: number) => {
  streets.value.splice(i, 1)
  if (!streets.value.length) streets.value.push('')
  invalidate()
}
const moveStreet = (from: number, to: number) => {
  streets.value = moveItem(streets.value, from, to)
  invalidate()
}
const setStreet = (i: number, value: string) => {
  streets.value[i] = value
  invalidate()
}

async function findCrossings() {
  const result = await guard('finding', () => routeApi.crossings(city.value.trim(), filledStreets.value))
  if (!result) return
  crossings.value = result
  choices.value = {}
  // Show the names as the map knows them ("Carrer de Verdi"), keeping the rest as typed
  streets.value = result.streets.map((s) => s.name ?? s.query)
}
function useSuggestion(i: number, suggestion: string) {
  streets.value[i] = suggestion
  findCrossings()
}

// --- the route line ---
async function draw(list: Stop[]) {
  if (!start.value || !end.value) return
  if (list.length + 2 > MAX_TRACE_POINTS) {
    errorKey.value = ''
    notice.value = t('route.editor.tooMany')
    return
  }
  const result = await guard('tracing', () =>
    routeApi.trace(tracePoints(start.value!, list, end.value!)),
  )
  if (!result) return
  stops.value = list
  line.value = result.geojson
  distance.value = result.distance_m
  stale.value = false
  nextTick(() => mapRef.value?.fit())
}
const traceFromStreets = () =>
  draw(
    mergeStops(
      start.value!,
      resolved.value.filter((r): r is LatLng => r !== null),
      stops.value,
      end.value!,
    ),
  )
const recalculate = () => draw(stops.value)

// --- map interaction ---
function onMapClick(at: LatLng) {
  if (mode.value === 'start') {
    start.value = { ...at, label: start.value?.label ?? '' }
    mode.value = end.value ? 'none' : 'end'
    stale.value = !!line.value
  } else if (mode.value === 'end') {
    end.value = { ...at, label: end.value?.label ?? '' }
    mode.value = 'none'
    stale.value = !!line.value
  } else if (mode.value === 'waypoint' && start.value && end.value) {
    stops.value = insertStop(start.value, stops.value, end.value, { ...at, kind: 'waypoint' })
    stale.value = true
  } else if (mode.value === 'lluiment' || mode.value === 'carretillada') {
    points.value.push({ ...at, kind: mode.value, name: '' })
    selected.value = points.value.length - 1
  }
}
const moveEndpoint = (which: 'start' | 'end', at: LatLng) => {
  const place = which === 'start' ? start : end
  place.value = { ...at, label: place.value?.label ?? '' }
  stale.value = !!line.value
}
const moveStop = (i: number, at: LatLng) => {
  stops.value[i] = { ...stops.value[i], ...at }
  stale.value = true
}
const removeStop = (i: number) => {
  stops.value.splice(i, 1)
  stale.value = true
}
const movePoint = (i: number, at: LatLng) => (points.value[i] = { ...points.value[i], ...at })
const patchPoint = (i: number, patch: Partial<RoutePoint>) =>
  (points.value[i] = { ...points.value[i], ...patch })
function removePoint(i: number) {
  points.value.splice(i, 1)
  selected.value = null
}
function pickCandidate(i: number) {
  if (nextToChoose.value >= 0) choices.value[nextToChoose.value] = candidates.value[i]
}

async function save() {
  if (!canSave.value) return
  const saved = await guard('saving', () =>
    routeApi.save(props.eventId, {
      city: city.value.trim() || DEFAULT_CITY,
      start: start.value!,
      end: end.value!,
      streets: filledStreets.value,
      waypoints: stops.value,
      geojson: line.value!,
      points: points.value.map(({ kind, lat, lng, name }) => ({ kind, lat, lng, name: name.trim() })),
    }),
  )
  if (saved) emit('saved', saved)
}

const pairText = (i: number) => {
  const pair = crossings.value!.pairs[i]
  const params = { a: name(pair.from_index), b: name(pair.to_index), n: pair.options.length }
  return t(`route.editor.pair.${pair.status}`, params)
}
const squareNote = (i: number) => {
  const pair = crossings.value!.pairs[i]
  const squares = crossings.value!.streets
  return pair.status === 'ok' && (squares[pair.from_index].is_square || squares[pair.to_index].is_square)
}
</script>

<template>
  <section class="editor" :aria-label="t('route.editor.title')">
    <h3 class="title-s">{{ t('route.editor.title') }}</h3>

    <FormField id="route-city" v-model="city" :label="t('route.editor.city')" :hint="t('route.editor.cityHint')" />

    <fieldset class="streets">
      <legend>{{ t('route.editor.streets') }}</legend>
      <p class="hint">{{ t('route.editor.streetsHint') }}</p>
      <div v-for="(street, i) in streets" :key="i" class="street">
        <div class="street__row">
          <FormField
            :id="`route-street-${i}`"
            :model-value="street"
            :label="t('route.editor.streetLabel', { n: i + 1 })"
            :placeholder="t('route.editor.streetPlaceholder')"
            @update:model-value="setStreet(i, $event)"
          />
          <div class="street__btns">
            <button type="button" :disabled="i === 0" :aria-label="t('route.editor.moveUp', { name: street || i + 1 })" @click="moveStreet(i, i - 1)">↑</button>
            <button type="button" :disabled="i === streets.length - 1" :aria-label="t('route.editor.moveDown', { name: street || i + 1 })" @click="moveStreet(i, i + 1)">↓</button>
            <button type="button" :aria-label="t('route.editor.removeStreet', { name: street || i + 1 })" @click="removeStreet(i)">×</button>
          </div>
        </div>
        <template v-if="crossings?.streets[i]">
          <p v-if="crossings.streets[i].status === 'ok'" class="ok">
            {{ t('route.editor.streetOk', { name: crossings.streets[i].name }) }}<template v-if="crossings.streets[i].is_square"> ({{ t('route.editor.square') }})</template>
          </p>
          <p v-else class="err" role="alert">
            {{ t(`route.editor.streetStatus.${crossings.streets[i].status}`, { query: crossings.streets[i].query }) }}
          </p>
          <div v-if="crossings.streets[i].suggestions.length" class="suggest">
            <span>{{ t('route.editor.didYouMean') }}</span>
            <BaseButton v-for="s in crossings.streets[i].suggestions" :key="s" variant="ghost" size="sm" @click="useSuggestion(i, s)">{{ s }}</BaseButton>
          </div>
        </template>
      </div>
      <BaseButton variant="ghost" size="sm" :disabled="streets.length >= MAX_STREETS" @click="addStreet">
        {{ t('route.editor.addStreet') }}
      </BaseButton>
      <BaseButton size="sm" :disabled="!filledStreets.length || busy !== ''" @click="findCrossings">
        {{ busy === 'finding' ? t('route.editor.finding') : t('route.editor.findCrossings') }}
      </BaseButton>
    </fieldset>

    <ul v-if="crossings?.pairs.length" class="pairs">
      <li v-for="(pair, i) in crossings.pairs" :key="i" :class="`pair pair--${pair.status}`">
        <span>{{ pairText(i) }}<template v-if="squareNote(i)"> {{ t('route.editor.pair.atSquare') }}</template></span>
        <div v-if="pair.status === 'multiple'" class="choices" role="radiogroup">
          <label v-for="(option, k) in pair.options" :key="k">
            <input
              type="radio"
              :name="`pair-${i}`"
              :checked="choices[i] === option"
              @change="choices[i] = option"
            />
            {{ t('route.editor.pair.option', { n: k + 1 }) }}
          </label>
        </div>
      </li>
    </ul>

    <div class="modes">
      <BaseTabs v-model="mode" :items="modeItems" :label="t('route.editor.modeLabel')" />
      <p class="hint">{{ t('route.editor.clickHint') }}</p>
    </div>

    <RouteMap
      ref="mapRef"
      editable
      :label="t('route.mapLabel')"
      :line="leafletLine"
      :points="points"
      :start="start"
      :end="end"
      :stops="stops"
      :candidates="candidates"
      :selected="selected"
      @map-click="onMapClick"
      @point-move="movePoint"
      @point-select="selected = $event"
      @stop-move="moveStop"
      @end-move="moveEndpoint"
      @candidate-pick="pickCandidate"
    />

    <div class="legend-row">
      <RouteLegend :points="points" />
      <span v-if="line" class="dist">{{ t('route.distance') }}: <b>{{ formatDistance(distance) }}</b></span>
    </div>

    <p v-if="!start || !end" class="hint">{{ t('route.editor.startEndMissing') }}</p>
    <div class="labels">
      <FormField v-if="start" id="route-start-label" :model-value="start.label" :label="t('route.editor.startLabel')" @update:model-value="start = { ...start!, label: $event }" />
      <FormField v-if="end" id="route-end-label" :model-value="end.label" :label="t('route.editor.endLabel')" @update:model-value="end = { ...end!, label: $event }" />
    </div>

    <div class="trace">
      <BaseButton variant="fire" :disabled="!canTraceFromStreets" @click="traceFromStreets">
        {{ busy === 'tracing' ? t('route.editor.tracing') : t('route.editor.trace') }}
      </BaseButton>
      <BaseButton v-if="line" variant="ghost" :disabled="!start || !end || busy !== ''" @click="recalculate">
        {{ t('route.editor.recalculate') }}
      </BaseButton>
    </div>
    <p v-if="stale" class="warn">{{ t('route.editor.retraceNeeded') }}</p>

    <div class="blk">
      <h4 class="title-s">{{ t('route.editor.waypoints') }}</h4>
      <p v-if="!manualStops.length" class="hint">{{ t('route.editor.noWaypoints') }}</p>
      <ul class="list">
        <li v-for="({ index }, n) in manualStops" :key="index">
          <span>{{ t('route.editor.waypointN', { n: n + 1 }) }}</span>
          <button type="button" :aria-label="t('route.editor.removeWaypoint', { n: n + 1 })" @click="removeStop(index)">×</button>
        </li>
      </ul>
    </div>

    <div class="blk">
      <h4 class="title-s">{{ t('route.editor.points') }}</h4>
      <p v-if="!points.length" class="hint">{{ t('route.editor.noPoints') }}</p>
      <ul class="list">
        <li v-for="(p, i) in points" :key="i" :class="{ on: i === selected }">
          <button type="button" class="pick" @click="selected = i">
            <RoutePointBadge :kind="p.kind" :size="20" />
            <span>{{ p.name || t('route.editor.unnamed') }}</span>
            <em>{{ t(`route.kind.${p.kind}`) }}</em>
          </button>
        </li>
      </ul>
      <RoutePointForm
        v-if="selected !== null && points[selected]"
        :point="points[selected]"
        :index="selected"
        @update="patchPoint(selected, $event)"
        @remove="removePoint(selected)"
        @close="selected = null"
      />
    </div>

    <p v-if="errorKey" class="err" role="alert">{{ t(errorKey) }}</p>
    <p v-if="notice" class="warn" role="status">{{ notice }}</p>

    <div class="actions">
      <BaseButton :disabled="!canSave" @click="save">
        {{ busy === 'saving' ? t('route.editor.saving') : t('route.editor.save') }}
      </BaseButton>
      <BaseButton variant="ghost" @click="emit('cancel')">{{ t('route.editor.cancel') }}</BaseButton>
      <span v-if="!line" class="hint">{{ t('route.editor.needTrace') }}</span>
    </div>
  </section>
</template>

<style scoped>
.editor {
  display: grid;
  gap: 16px;
  padding: 20px;
  background: var(--color-card);
  border: var(--border);
}
.streets {
  display: grid;
  gap: 10px;
  justify-items: start;
  margin: 0;
  padding: 0;
  border: 0;
}
.streets legend {
  padding: 0;
  font-weight: 600;
}
.street {
  width: 100%;
}
.street__row {
  display: flex;
  gap: 8px;
  align-items: flex-end;
}
.street__row :deep(.field) {
  flex: 1;
}
.street__btns {
  display: flex;
  gap: 4px;
}
.street__btns button,
.list button:not(.pick) {
  min-width: 44px;
  min-height: 44px;
  background: none;
  border: var(--border);
  color: var(--color-ink);
  cursor: pointer;
}
.street__btns button:disabled {
  opacity: 0.4;
  cursor: not-allowed;
}
.suggest {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  align-items: center;
  margin-top: 6px;
}
.pairs,
.list {
  display: grid;
  gap: 8px;
  margin: 0;
  padding: 0;
  list-style: none;
}
.pair {
  padding: 8px 12px;
  border-left: 4px solid var(--color-line);
}
.pair--ok {
  border-color: #2f6b2f;
}
.pair--multiple {
  border-color: #1f5fa8;
}
.pair--none,
.pair--unknown {
  border-color: #a3410a;
}
.choices {
  display: flex;
  flex-wrap: wrap;
  gap: 16px;
  margin-top: 6px;
}
.list li {
  display: flex;
  align-items: center;
  gap: 10px;
  justify-content: space-between;
}
.list li.on {
  outline: 2px solid var(--color-crimson-accent);
}
.pick {
  display: flex;
  flex: 1;
  align-items: center;
  gap: 10px;
  min-height: 44px;
  padding: 0 8px;
  background: none;
  border: 0;
  color: var(--color-ink);
  text-align: left;
  cursor: pointer;
}
.pick em {
  margin-left: auto;
  font-style: normal;
  color: var(--color-crimson-accent);
}
.labels,
.trace,
.actions,
.legend-row {
  display: flex;
  flex-wrap: wrap;
  gap: 12px;
  align-items: center;
}
.legend-row {
  justify-content: space-between;
}
.labels :deep(.field) {
  flex: 1 1 220px;
}
.hint {
  margin: 0;
  font-style: italic;
  color: var(--color-ink-soft);
}
.ok {
  margin: 4px 0 0;
  color: #2f6b2f;
}
.err {
  margin: 4px 0 0;
  color: #a3410a;
}
.warn {
  margin: 0;
  color: #8a5a00;
}
.blk {
  display: grid;
  gap: 8px;
}
</style>
