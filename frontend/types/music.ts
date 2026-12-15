export type SeatState = 'going' | 'open' | 'priority_only' | 'full' | 'closed' | 'cancelled'
export type MyStatus = 'none' | 'going' | 'attended' | 'pending_validation' | 'absent'

export interface Rehearsal {
  id: string
  rehearsal_date: string
  start_time: string
  location: string
  is_past: boolean
  validated: boolean
  cancelled: boolean
  count: number
  seats: { general_filled: number; reserved_filled: number; supporter_filled: number; director_filled: number }
  attendees: { id: string; first_name: string; last_name: string; member_type: 'titular' | 'supporter' }[]
  me: { state: SeatState; status: MyStatus }
}

export interface RollCallPerson {
  id: string
  first_name: string
  last_name: string
  member_type: 'titular' | 'supporter'
  priority: boolean
  attended: boolean | null
  walk_in: boolean
}

export interface RollCall {
  rehearsal: Rehearsal
  people: RollCallPerson[]
  came: number
  absent: number
  pending: number
}

export interface AttendanceRow {
  id: string
  first_name: string
  last_name: string
  member_type: 'titular' | 'supporter'
  rehearsals_attended: number
  minimum: number
  below_minimum: boolean
  // Present only for music directors
  good_level?: boolean
  has_priority?: boolean
}

export interface MyStats {
  year: number
  rehearsals_attended: number
  rehearsals_minimum: number
  rehearsals_missing: number
  bolos_attended: number
  bolos_total: number
}
