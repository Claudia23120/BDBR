import { describe, expect, it } from 'vitest'

import type { Rehearsal } from '../types/music'
import { directorChip, hasStarted, joinButton, memberChip, validationNote } from '../utils/music'

const base = (over: Partial<Rehearsal> & { me?: Partial<Rehearsal['me']> } = {}): Rehearsal => ({
  id: 'r1',
  rehearsal_date: '2027-01-13',
  start_time: '20:30:00',
  location: 'Local',
  is_past: false,
  validated: false,
  cancelled: false,
  count: 0,
  seats: { general_filled: 0, reserved_filled: 0, supporter_filled: 0, director_filled: 0 },
  attendees: [],
  ...over,
  me: { state: 'open', status: 'none', ...over.me },
})

describe('member view', () => {
  it('offers to sign up when there is room', () => {
    expect(joinButton(base())).toEqual({ key: 'music.button.join', disabled: false, variant: 'fire' })
    expect(memberChip(base())).toEqual({ key: 'music.state.open', tone: 'ok' })
  })

  it('lets me cancel when I am going', () => {
    const r = base({ me: { state: 'going', status: 'going' } })
    expect(joinButton(r)).toMatchObject({ key: 'music.button.leave', disabled: false })
    expect(memberChip(r).key).toBe('music.state.going')
  })

  it('blocks the button on a full day or when only priority seats are left', () => {
    expect(joinButton(base({ me: { state: 'full' } }))).toMatchObject({ disabled: true, key: 'music.button.full' })
    expect(joinButton(base({ me: { state: 'priority_only' } }))).toMatchObject({
      disabled: true,
      key: 'music.button.priorityOnly',
    })
  })

  it('shows the validation story of past days', () => {
    const past = (status: Rehearsal['me']['status']) => base({ is_past: true, me: { status } })
    expect(memberChip(past('attended')).key).toBe('music.state.attended')
    expect(memberChip(past('pending_validation')).key).toBe('music.state.pending')
    expect(memberChip(past('none')).key).toBe('music.state.past')
    expect(validationNote(past('attended'))).toBe('music.note.validated')
    expect(validationNote(past('pending_validation'))).toBe('music.note.waiting')
    expect(validationNote(base({ me: { status: 'going' } }))).toBe('music.note.willValidate')
    expect(validationNote(base())).toBeNull()
  })
})

describe('cancelled day', () => {
  const cancelled = base({ cancelled: true, me: { state: 'cancelled', status: 'going' } })

  it('closes the sign-up and says so to everybody', () => {
    expect(joinButton(cancelled)).toMatchObject({ disabled: true, key: 'music.button.cancelled' })
    expect(memberChip(cancelled).key).toBe('music.state.cancelled')
    expect(directorChip(cancelled).key).toBe('music.state.cancelled')
    expect(validationNote(cancelled)).toBeNull()
  })
})

describe('director view', () => {
  it('summarises a day', () => {
    expect(directorChip(base()).key).toBe('music.state.nobody')
    expect(directorChip(base({ count: 2 })).key).toBe('music.state.open')
    const full = base({ count: 8, seats: { general_filled: 3, reserved_filled: 3, supporter_filled: 1, director_filled: 1 } })
    expect(directorChip(full).key).toBe('music.state.full')
    expect(directorChip(base({ is_past: true })).key).toBe('music.state.pending')
    expect(directorChip(base({ is_past: true, validated: true })).key).toBe('music.state.validated')
  })

  it('marks attendance from the day itself', () => {
    expect(hasStarted('2026-12-14', '2026-12-14')).toBe(true)
    expect(hasStarted('2026-12-15', '2026-12-14')).toBe(false)
  })
})
