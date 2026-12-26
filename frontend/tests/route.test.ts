import { describe, expect, it } from 'vitest'

import {
  formatDistance,
  insertIndex,
  insertStop,
  mergeStops,
  moveItem,
  routeErrorKey,
  toLeafletLine,
  tracePoints,
} from '../utils/route'

const start = { lat: 41.4, lng: 2.17 }
const end = { lat: 41.4, lng: 2.19 }

describe('moveItem', () => {
  it('reorders without touching the original', () => {
    const streets = ['A', 'B', 'C']
    expect(moveItem(streets, 0, 2)).toEqual(['B', 'C', 'A'])
    expect(moveItem(streets, 2, 1)).toEqual(['A', 'C', 'B'])
    expect(streets).toEqual(['A', 'B', 'C'])
  })
  it('ignores impossible moves', () => {
    expect(moveItem(['A', 'B'], 0, 5)).toEqual(['A', 'B'])
    expect(moveItem(['A', 'B'], -1, 0)).toEqual(['A', 'B'])
  })
})

describe('waypoints', () => {
  it('goes to the leg of the walk it lies closest to', () => {
    const stops = [
      { lat: 41.4, lng: 2.175 },
      { lat: 41.4, lng: 2.18 },
    ]
    expect(insertIndex(start, stops, end, { lat: 41.4005, lng: 2.1725 })).toBe(0)
    expect(insertIndex(start, stops, end, { lat: 41.4005, lng: 2.1775 })).toBe(1)
    expect(insertIndex(start, stops, end, { lat: 41.4005, lng: 2.1875 })).toBe(2)
  })
  it('works with no stops at all', () => {
    expect(insertIndex(start, [], end, { lat: 41.401, lng: 2.18 })).toBe(0)
  })
  it('is inserted in order', () => {
    const first = { lat: 41.4, lng: 2.18, kind: 'crossing' as const }
    const added = insertStop(start, [first], end, { lat: 41.4, lng: 2.175, kind: 'waypoint' })
    expect(added.map((s) => s.kind)).toEqual(['waypoint', 'crossing'])
  })
  it('survive when the crossings are recalculated, crossings do not', () => {
    const old = [
      { lat: 41.4, lng: 2.175, kind: 'crossing' as const },
      { lat: 41.4, lng: 2.183, kind: 'waypoint' as const },
    ]
    const merged = mergeStops(start, [{ lat: 41.4, lng: 2.18 }], old, end)
    expect(merged.map((s) => [s.kind, s.lng])).toEqual([
      ['crossing', 2.18],
      ['waypoint', 2.183],
    ])
  })
})

describe('route data', () => {
  it('flips GeoJSON [lng, lat] to Leaflet [lat, lng]', () => {
    const line = { type: 'LineString' as const, coordinates: [[2.17, 41.4] as [number, number]] }
    expect(toLeafletLine(line)).toEqual([[41.4, 2.17]])
    expect(toLeafletLine(null)).toEqual([])
  })
  it('builds the points sent to the router: start, stops, end, without extra fields', () => {
    const points = tracePoints(start, [{ lat: 41.4, lng: 2.18, kind: 'waypoint' } as never], end)
    expect(points).toHaveLength(3)
    expect(points[1]).toEqual({ lat: 41.4, lng: 2.18 })
  })
  it('formats distances', () => {
    expect(formatDistance(850.4)).toBe('850 m')
    expect(formatDistance(2400)).toMatch(/^2[,.]4 km$/)
  })
})

describe('routeErrorKey', () => {
  it('maps known backend codes to texts', () => {
    expect(routeErrorKey({ data: { detail: 'overpass_rate_limited' } })).toBe(
      'route.error.overpass_rate_limited',
    )
    expect(routeErrorKey({ data: { detail: 'ors_no_route' } })).toBe('route.error.ors_no_route')
  })
  it('falls back to a generic text for anything else', () => {
    expect(routeErrorKey({ data: { detail: 'whatever' } })).toBe('route.error.generic')
    expect(routeErrorKey(new Error('network'))).toBe('route.error.generic')
    expect(routeErrorKey(undefined)).toBe('route.error.generic')
  })
})
