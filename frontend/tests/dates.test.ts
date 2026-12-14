import { describe, expect, it } from 'vitest'

import { dayAndMonth, hhmm, longDate, monthGrid, monthRange, timeRange, todayIso } from '../utils/dates'

describe('dates', () => {
  it('formats long Catalan dates', () => {
    expect(longDate('2027-02-13')).toBe('Dissabte, 13 de febrer de 2027')
    expect(longDate('2026-12-17')).toBe('Dijous, 17 de desembre de 2026')
  })

  it('elides "de" before vowels', () => {
    expect(dayAndMonth('2027-04-10')).toBe("10 d'abril")
    expect(dayAndMonth('2027-08-01')).toBe("1 d'agost")
    expect(dayAndMonth('2027-10-05')).toBe("5 d'octubre")
    expect(dayAndMonth('2027-03-04')).toBe('4 de març')
  })

  it('formats time ranges', () => {
    expect(hhmm('19:30:00')).toBe('19:30')
    expect(timeRange('19:30:00', '22:00:00')).toBe('19:30 – 22:00')
    expect(timeRange('19:30:00', null)).toBe('19:30')
    expect(timeRange(null, null)).toBe('')
  })

  it('builds a Monday-first grid with whole weeks', () => {
    const grid = monthGrid(2026, 11) // December 2026 starts on a Tuesday
    expect(grid.length % 7).toBe(0)
    expect(grid[0].iso).toBe('2026-11-30')
    expect(grid[0].inMonth).toBe(false)
    expect(grid[1]).toMatchObject({ iso: '2026-12-01', day: 1, inMonth: true })
    expect(grid.filter((c) => c.inMonth)).toHaveLength(31)
  })

  it('gives the first and last day of a month', () => {
    expect(monthRange(2028, 1)).toEqual({ from: '2028-02-01', to: '2028-02-29' })
  })

  it('formats today as an ISO date', () => {
    expect(todayIso(new Date(2026, 11, 14))).toBe('2026-12-14')
  })
})
