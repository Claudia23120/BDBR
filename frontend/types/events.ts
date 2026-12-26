export type EventKind = 'bolo' | 'meeting'
export type EventStatus = 'open' | 'cancelled'

export interface EventSummary {
  id: string
  kind: EventKind
  title: string
  description: string
  location: string
  event_date: string
  start_time: string | null
  end_time: string | null
  status: EventStatus
  is_past: boolean
  attendee_count: number
  me_attending: boolean
  me_brings_car: boolean
  me_wants_spoken_dance: boolean
}

export interface Person {
  id: string
  first_name: string
  last_name: string
}

export interface Attendee extends Person {
  member_type: 'titular' | 'supporter'
  brings_car: boolean
  wants_spoken_dance: boolean
}

export interface EventFile {
  id: string
  filename: string
  size_bytes: number
  content_type: string
  uploaded_by_name: string | null
  created_at: string
}

export interface EventComment extends Person {
  id: string
  user_id: string
  body: string
  created_at: string
  can_delete: boolean
}

export interface EventDetail extends EventSummary {
  meeting_point: string | null
  agenda: string[]
  responsibles: Person[]
  schedule: { time: string; text: string }[]
  attendees: Attendee[]
  files: EventFile[]
}

export const eventPath = (event: Pick<EventSummary, 'id' | 'kind'>) =>
  `/${event.kind === 'bolo' ? 'bolos' : 'reunions'}/${event.id}`
