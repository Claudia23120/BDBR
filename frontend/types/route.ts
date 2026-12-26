export type PointKind = 'lluiment' | 'carretillada'

export interface LatLng {
  lat: number
  lng: number
}
export interface Place extends LatLng {
  label: string
}
/** A place the walk goes through between start and end */
export interface Stop extends LatLng {
  kind: 'crossing' | 'waypoint'
}
/** An important point: a lluïment or a carretillada */
export interface RoutePoint extends LatLng {
  id?: string
  kind: PointKind
  name: string
}
export interface LineString {
  type: 'LineString'
  coordinates: [number, number][] // [lng, lat], as GeoJSON
}
export interface Route {
  id: string
  event_id: string
  city: string
  start: Place
  end: Place
  streets: string[]
  waypoints: Stop[]
  geojson: LineString
  distance_m: number
  points: RoutePoint[]
  updated_at: string | null
}
/** What the editor sends when saving (the server works out the distance itself) */
export interface RouteDraft {
  city: string
  start: Place
  end: Place
  streets: string[]
  waypoints: Stop[]
  geojson: LineString
  points: RoutePoint[]
}

export interface StreetResult {
  query: string
  status: 'ok' | 'not_found' | 'ambiguous'
  name: string | null
  is_square: boolean
  suggestions: string[]
}
export interface PairResult {
  from_index: number
  to_index: number
  status: 'ok' | 'multiple' | 'none' | 'unknown'
  options: LatLng[]
}
export interface CrossingsResult {
  streets: StreetResult[]
  pairs: PairResult[]
}
export interface TraceResult {
  geojson: LineString
  distance_m: number
}
