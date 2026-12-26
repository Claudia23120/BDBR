<script setup lang="ts">
import type { LatLng, Place, RoutePoint, Stop } from '~/types/route'
import { BARCELONA_CENTER, POINT_KINDS } from '../../utils/route'

// The map of a route. Without `editable` it is a plain viewer: zoom and pan only, no draggable
// marker, no click handling. The editor passes `editable` and listens to the events.
const props = withDefaults(
  defineProps<{
    line: [number, number][]
    points: RoutePoint[]
    start?: Place | null
    end?: Place | null
    stops?: Stop[]
    /** Crossings the admin has to choose between, drawn as numbered markers */
    candidates?: LatLng[]
    selected?: number | null
    editable?: boolean
    label: string
  }>(),
  { start: null, end: null, stops: () => [], candidates: () => [], selected: null, editable: false },
)
const emit = defineEmits<{
  'map-click': [at: LatLng]
  'point-move': [index: number, at: LatLng]
  'point-select': [index: number]
  'stop-move': [index: number, at: LatLng]
  'end-move': [which: 'start' | 'end', at: LatLng]
  'candidate-pick': [index: number]
}>()

type LeafletMap = { fitBounds: (b: [number, number][], o?: object) => void }
const map = ref<{ leafletObject?: LeafletMap }>()

function fit() {
  const target = map.value?.leafletObject
  const all: [number, number][] = [
    ...props.line,
    ...props.points.map((p): [number, number] => [p.lat, p.lng]),
    ...(props.start ? [[props.start.lat, props.start.lng] as [number, number]] : []),
    ...(props.end ? [[props.end.lat, props.end.lng] as [number, number]] : []),
  ]
  if (target && all.length) target.fitBounds(all, { padding: [32, 32], maxZoom: 17 })
}
defineExpose({ fit })

const at = (event: { target?: { getLatLng?: () => { lat: number; lng: number } } }): LatLng | null => {
  const ll = event.target?.getLatLng?.()
  return ll ? { lat: ll.lat, lng: ll.lng } : null
}
const clicked = (event: { latlng?: { lat: number; lng: number } }) => {
  if (props.editable && event.latlng) emit('map-click', { lat: event.latlng.lat, lng: event.latlng.lng })
}
const moved = (event: Parameters<typeof at>[0], then: (to: LatLng) => void) => {
  const to = at(event)
  if (props.editable && to) then(to)
}
</script>

<template>
  <div class="map" role="region" :aria-label="label">
    <LMap
      ref="map"
      :zoom="13"
      :center="BARCELONA_CENTER"
      :use-global-leaflet="false"
      :options="{ scrollWheelZoom: true }"
      @ready="fit"
      @click="clicked"
    >
      <LTileLayer
        url="https://tile.openstreetmap.org/{z}/{x}/{y}.png"
        attribution="&copy; <a href='https://www.openstreetmap.org/copyright'>OpenStreetMap</a>"
        layer-type="base"
        name="OpenStreetMap"
        :max-zoom="19"
      />
      <LPolyline v-if="line.length" :lat-lngs="line" color="#6d1412" :weight="5" :opacity="0.85" />

      <LMarker
        v-if="start"
        :lat-lng="[start.lat, start.lng]"
        :draggable="editable"
        @dragend="moved($event, (to) => emit('end-move', 'start', to))"
      >
        <LIcon :icon-size="[30, 30]" :icon-anchor="[15, 15]" class-name="rt-icon">
          <span class="rt-end rt-end--start">A</span>
        </LIcon>
      </LMarker>
      <LMarker
        v-if="end"
        :lat-lng="[end.lat, end.lng]"
        :draggable="editable"
        @dragend="moved($event, (to) => emit('end-move', 'end', to))"
      >
        <LIcon :icon-size="[30, 30]" :icon-anchor="[15, 15]" class-name="rt-icon">
          <span class="rt-end rt-end--finish">B</span>
        </LIcon>
      </LMarker>

      <template v-if="editable">
        <LMarker
          v-for="(stop, i) in stops"
          :key="`stop-${i}`"
          :lat-lng="[stop.lat, stop.lng]"
          :draggable="true"
          @dragend="moved($event, (to) => emit('stop-move', i, to))"
        >
          <LIcon :icon-size="[16, 16]" :icon-anchor="[8, 8]" class-name="rt-icon">
            <span class="rt-stop" :class="{ 'rt-stop--cross': stop.kind === 'crossing' }" />
          </LIcon>
        </LMarker>
        <LMarker
          v-for="(c, i) in candidates"
          :key="`cand-${i}`"
          :lat-lng="[c.lat, c.lng]"
          @click="emit('candidate-pick', i)"
        >
          <LIcon :icon-size="[28, 28]" :icon-anchor="[14, 14]" class-name="rt-icon">
            <span class="rt-candidate">{{ i + 1 }}</span>
          </LIcon>
        </LMarker>
      </template>

      <LMarker
        v-for="(p, i) in points"
        :key="`point-${i}`"
        :lat-lng="[p.lat, p.lng]"
        :draggable="editable"
        :title="p.name"
        @click="editable && emit('point-select', i)"
        @dragend="moved($event, (to) => emit('point-move', i, to))"
      >
        <LIcon :icon-size="[34, 34]" :icon-anchor="[17, 17]" class-name="rt-icon">
          <span
            class="rt-pin"
            :class="{ 'rt-pin--round': POINT_KINDS[p.kind].round, 'rt-pin--on': i === selected }"
            :style="{ background: POINT_KINDS[p.kind].color }"
          >{{ POINT_KINDS[p.kind].glyph }}</span>
        </LIcon>
      </LMarker>
    </LMap>
  </div>
</template>

<style>
/* Leaflet draws markers outside the component, so these styles are not scoped */
.rt-icon {
  background: none;
  border: 0;
}
.rt-pin,
.rt-end,
.rt-candidate {
  display: flex;
  align-items: center;
  justify-content: center;
  color: #fff;
  font: 600 18px/1 sans-serif;
  border: 3px solid #fff;
  box-shadow: 0 1px 5px rgb(0 0 0 / 0.5);
}
.rt-pin {
  width: 34px;
  height: 34px;
  border-radius: 6px;
}
.rt-pin--round {
  border-radius: 50%;
}
.rt-pin--on {
  outline: 3px solid #120807;
}
.rt-end {
  width: 30px;
  height: 30px;
  border-radius: 50%;
  font-size: 15px;
}
.rt-end--start {
  background: #2f6b2f;
}
.rt-end--finish {
  background: #120807;
}
.rt-stop {
  display: block;
  width: 16px;
  height: 16px;
  background: #fff;
  border: 3px solid #6d1412;
  border-radius: 50%;
  box-shadow: 0 1px 3px rgb(0 0 0 / 0.5);
}
.rt-stop--cross {
  border-color: #4a2a26;
  border-radius: 3px;
}
.rt-candidate {
  width: 28px;
  height: 28px;
  background: #1f5fa8;
  border-radius: 50%;
  font-size: 14px;
  cursor: pointer;
}
</style>

<style scoped>
.map {
  position: relative;
  height: clamp(320px, 55vh, 560px);
  border: var(--border);
  background: var(--color-linen-dark);
}
.map :deep(.leaflet-container) {
  height: 100%;
  font-family: inherit;
}
</style>
