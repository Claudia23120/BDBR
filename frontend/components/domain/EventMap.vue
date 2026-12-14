<script setup lang="ts">
import L from 'leaflet'
import 'leaflet/dist/leaflet.css'

const props = defineProps<{ lat: number; lng: number; label: string }>()

const el = ref<HTMLElement | null>(null)
let map: L.Map | null = null
let marker: L.Marker | null = null

const pin = L.divIcon({
  className: 'map-pin',
  html: '<span></span>',
  iconSize: [22, 22],
  iconAnchor: [11, 11],
})

onMounted(() => {
  map = L.map(el.value!, { scrollWheelZoom: false }).setView([props.lat, props.lng], 16)
  L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png', {
    maxZoom: 19,
    attribution: '© <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>',
  }).addTo(map)
  marker = L.marker([props.lat, props.lng], { icon: pin }).addTo(map)
})

watch(
  () => [props.lat, props.lng],
  ([lat, lng]) => {
    map?.setView([lat, lng], 16)
    marker?.setLatLng([lat, lng])
  },
)

onBeforeUnmount(() => map?.remove())
</script>

<template>
  <div ref="el" class="map" role="img" :aria-label="label" />
</template>

<style scoped>
.map {
  height: 320px;
  background: #e7d4b5;
}
@media (max-width: 767px) {
  .map {
    height: 240px;
  }
}
</style>
