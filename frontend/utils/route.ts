import type { LatLng, LineString, PointKind, Stop } from '~/types/route'

export const DEFAULT_CITY = 'Barcelona'
export const BARCELONA_CENTER: [number, number] = [41.3874, 2.1686]
export const MAX_STREETS = 30
export const MAX_TRACE_POINTS = 50

/** Look of each kind of important point. Colour, shape and glyph all differ, so the two stay
 *  distinguishable for colour-blind people too. */
export const POINT_KINDS: Record<PointKind, { color: string; glyph: string; round: boolean }> = {
  lluiment: { color: '#e8822e', glyph: '★', round: true },
  carretillada: { color: '#8e1b17', glyph: '✸', round: false },
}
export const POINT_KIND_LIST = Object.keys(POINT_KINDS) as PointKind[]

export function moveItem<T>(list: T[], from: number, to: number): T[] {
  if (from === to || from < 0 || to < 0 || from >= list.length || to >= list.length) return [...list]
  const copy = [...list]
  const [item] = copy.splice(from, 1)
  copy.splice(to, 0, item)
  return copy
}

/** GeoJSON is [lng, lat]; Leaflet wants [lat, lng] */
export function toLeafletLine(line: LineString | null | undefined): [number, number][] {
  return (line?.coordinates ?? []).map(([lng, lat]) => [lat, lng])
}

export function formatDistance(meters: number): string {
  if (meters < 1000) return `${Math.round(meters)} m`
  return `${(meters / 1000).toLocaleString('ca-ES', { maximumFractionDigits: 1 })} km`
}

/** Squared distance from p to the segment a-b, on a flat approximation (fine for a street walk) */
function segmentDistance(p: LatLng, a: LatLng, b: LatLng): number {
  const k = Math.cos((p.lat * Math.PI) / 180)
  const px = p.lng * k, py = p.lat
  const ax = a.lng * k, ay = a.lat
  const bx = b.lng * k, by = b.lat
  const dx = bx - ax, dy = by - ay
  const length = dx * dx + dy * dy
  const t = length === 0 ? 0 : Math.max(0, Math.min(1, ((px - ax) * dx + (py - ay) * dy) / length))
  const cx = ax + t * dx, cy = ay + t * dy
  return (px - cx) ** 2 + (py - cy) ** 2
}

/** Where in the list of stops a new waypoint belongs: after the stop whose leg passes closest */
export function insertIndex(start: LatLng, stops: LatLng[], end: LatLng, point: LatLng): number {
  const path = [start, ...stops, end]
  let best = 0
  let bestDistance = Infinity
  for (let i = 0; i < path.length - 1; i++) {
    const d = segmentDistance(point, path[i], path[i + 1])
    if (d < bestDistance) {
      bestDistance = d
      best = i
    }
  }
  return best
}

export function insertStop(start: LatLng, stops: Stop[], end: LatLng, stop: Stop): Stop[] {
  const copy = [...stops]
  copy.splice(insertIndex(start, stops, end, stop), 0, stop)
  return copy
}

/** New crossings replace the old ones; the waypoints the admin placed by hand are kept in place */
export function mergeStops(start: LatLng, crossings: LatLng[], waypoints: Stop[], end: LatLng): Stop[] {
  let stops: Stop[] = crossings.map((c) => ({ lat: c.lat, lng: c.lng, kind: 'crossing' }))
  for (const waypoint of waypoints.filter((w) => w.kind === 'waypoint')) {
    stops = insertStop(start, stops, end, waypoint)
  }
  return stops
}

export const tracePoints = (start: LatLng, stops: LatLng[], end: LatLng): LatLng[] =>
  [start, ...stops, end].map(({ lat, lng }) => ({ lat, lng }))

const ERROR_CODES = [
  'overpass_rate_limited',
  'overpass_unavailable',
  'ors_rate_limited',
  'ors_unavailable',
  'ors_not_configured',
  'ors_no_route',
]
/** i18n key for a failed API call, from the stable code the backend sends in `detail` */
export function routeErrorKey(error: unknown): string {
  const detail = (error as { data?: { detail?: unknown } })?.data?.detail
  return typeof detail === 'string' && ERROR_CODES.includes(detail)
    ? `route.error.${detail}`
    : 'route.error.generic'
}
