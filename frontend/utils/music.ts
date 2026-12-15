import type { Rehearsal } from '~/types/music'

export const SEATS_TOTAL = 8

export type Tone = 'default' | 'ok' | 'muted' | 'alert'

/** Label key and tone for the chip a member sees on a rehearsal. */
export function memberChip(r: Rehearsal): { key: string; tone: Tone } {
  if (r.cancelled) return { key: 'music.state.cancelled', tone: 'muted' }
  if (r.is_past) {
    if (r.me.status === 'attended') return { key: 'music.state.attended', tone: 'ok' }
    if (r.me.status === 'pending_validation') return { key: 'music.state.pending', tone: 'default' }
    return { key: 'music.state.past', tone: 'muted' }
  }
  switch (r.me.state) {
    case 'going':
      return { key: 'music.state.going', tone: 'ok' }
    case 'full':
      return { key: 'music.state.full', tone: 'default' }
    case 'priority_only':
      return { key: 'music.state.priorityOnly', tone: 'default' }
    default:
      return { key: 'music.state.open', tone: 'ok' }
  }
}

/** The sign-up button of a member: what it says, whether it works, how it looks. */
export function joinButton(r: Rehearsal): { key: string; disabled: boolean; variant: 'fire' | 'ghost' } {
  switch (r.me.state) {
    case 'cancelled':
      return { key: 'music.button.cancelled', disabled: true, variant: 'ghost' }
    case 'going':
      return { key: 'music.button.leave', disabled: false, variant: 'ghost' }
    case 'full':
      return { key: 'music.button.full', disabled: true, variant: 'ghost' }
    case 'priority_only':
      return { key: 'music.button.priorityOnly', disabled: true, variant: 'ghost' }
    default:
      return { key: 'music.button.join', disabled: false, variant: 'fire' }
  }
}

/** Note under the title for the rehearsals I'm signed up to. */
export function validationNote(r: Rehearsal): string | null {
  if (r.cancelled) return null
  if (r.me.status === 'none' || r.me.status === 'absent') return null
  if (!r.is_past) return 'music.note.willValidate'
  return r.me.status === 'attended' ? 'music.note.validated' : 'music.note.waiting'
}

/** Chip a director sees on a rehearsal. */
export function directorChip(r: Rehearsal): { key: string; tone: Tone } {
  if (r.cancelled) return { key: 'music.state.cancelled', tone: 'muted' }
  if (r.is_past) {
    return r.validated
      ? { key: 'music.state.validated', tone: 'ok' }
      : { key: 'music.state.pending', tone: 'default' }
  }
  const titularsFull =
    r.seats.general_filled + r.seats.reserved_filled >= 6 && r.seats.supporter_filled >= 1
  if (titularsFull) return { key: 'music.state.full', tone: 'default' }
  if (r.count === 0) return { key: 'music.state.nobody', tone: 'default' }
  return { key: 'music.state.open', tone: 'ok' }
}

/** True from the rehearsal day on: when attendance can be marked. */
export const hasStarted = (iso: string, today = todayIso()) => iso <= today
