import type { CrossingsResult, LatLng, Route, RouteDraft, TraceResult } from '~/types/route'

/** Calls of the route endpoints. The editor ones only work for admins: the backend enforces it. */
export function useRouteApi() {
  const api = useApi()
  return {
    load: (eventId: string) => api<Route | null>(`/events/${eventId}/route`),
    save: (eventId: string, draft: RouteDraft) =>
      api<Route>(`/events/${eventId}/route`, { method: 'PUT', body: draft }),
    remove: (eventId: string) => api<void>(`/events/${eventId}/route`, { method: 'DELETE' }),
    crossings: (city: string, streets: string[]) =>
      api<CrossingsResult>('/route-tools/crossings', { method: 'POST', body: { city, streets } }),
    trace: (points: LatLng[]) =>
      api<TraceResult>('/route-tools/trace', { method: 'POST', body: { points } }),
  }
}
