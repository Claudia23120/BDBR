// Date helpers for ISO strings coming from the API ("2027-02-13", "19:30:00").
// Everything is treated as a calendar date: no timezone conversion.

const MONTHS = [
  'gener', 'febrer', 'març', 'abril', 'maig', 'juny',
  'juliol', 'agost', 'setembre', 'octubre', 'novembre', 'desembre',
]
const MONTHS_SHORT = ['Gen', 'Feb', 'Mar', 'Abr', 'Mai', 'Jun', 'Jul', 'Ago', 'Set', 'Oct', 'Nov', 'Des']
const WEEKDAYS = ['diumenge', 'dilluns', 'dimarts', 'dimecres', 'dijous', 'divendres', 'dissabte']
const WEEKDAYS_SHORT = ['dg', 'dl', 'dt', 'dc', 'dj', 'dv', 'ds']

const pad = (n: number) => String(n).padStart(2, '0')

export function toIso(year: number, monthIndex: number, day: number): string {
  return `${year}-${pad(monthIndex + 1)}-${pad(day)}`
}

export function parseIso(iso: string) {
  const [year, month, day] = iso.split('-').map(Number)
  return { year, monthIndex: month - 1, day, weekday: new Date(year, month - 1, day).getDay() }
}

export const monthName = (monthIndex: number) => MONTHS[monthIndex]
export const monthShort = (monthIndex: number) => MONTHS_SHORT[monthIndex]
export const weekdayShort = (iso: string) => WEEKDAYS_SHORT[parseIso(iso).weekday]

const capitalize = (text: string) => text.charAt(0).toUpperCase() + text.slice(1)
// Catalan elides "de" before a vowel: "d'abril", "d'agost", "d'octubre"
const de = (month: string) => (/^[aeiou]/.test(month) ? "d'" : 'de ')

/** "Dissabte, 13 de febrer de 2027" */
export function longDate(iso: string): string {
  const { year, monthIndex, day, weekday } = parseIso(iso)
  return `${capitalize(WEEKDAYS[weekday])}, ${day} ${de(MONTHS[monthIndex])}${MONTHS[monthIndex]} de ${year}`
}

/** "17 de desembre" */
export function dayAndMonth(iso: string): string {
  const { monthIndex, day } = parseIso(iso)
  return `${day} ${de(MONTHS[monthIndex])}${MONTHS[monthIndex]}`
}

/** "19:30:00" -> "19:30" */
export const hhmm = (time: string | null | undefined) => (time ? time.slice(0, 5) : '')

/** "19:30 – 22:00", "19:30" or "" */
export function timeRange(start: string | null, end: string | null): string {
  const from = hhmm(start)
  const to = hhmm(end)
  if (from && to) return `${from} – ${to}`
  return from || ''
}

/** Monday-first month grid padded with the neighbouring months' days. */
export function monthGrid(year: number, monthIndex: number) {
  const lead = (new Date(year, monthIndex, 1).getDay() + 6) % 7
  const days = new Date(year, monthIndex + 1, 0).getDate()
  const total = Math.ceil((lead + days) / 7) * 7
  return Array.from({ length: total }, (_, i) => {
    const date = new Date(year, monthIndex, 1 - lead + i)
    return {
      iso: toIso(date.getFullYear(), date.getMonth(), date.getDate()),
      day: date.getDate(),
      inMonth: date.getMonth() === monthIndex,
    }
  })
}

export function monthRange(year: number, monthIndex: number) {
  const last = new Date(year, monthIndex + 1, 0).getDate()
  return { from: toIso(year, monthIndex, 1), to: toIso(year, monthIndex, last) }
}

export function todayIso(now = new Date()): string {
  return toIso(now.getFullYear(), now.getMonth(), now.getDate())
}
