const LETTERS = 'TRWAGMYFPDXBNJZSQVHLCKE'
const NIE_PREFIX: Record<string, string> = { X: '0', Y: '1', Z: '2' }

/** Upper-cased, without spaces or hyphens. */
export const cleanDni = (value: string) => value.replace(/[\s-]/g, '').toUpperCase()

/** Same rule as the API: DNI (8 digits) or NIE (X/Y/Z + 7 digits) with the right control letter. */
export function isValidDni(value: string): boolean {
  const match = /^([XYZ]\d{7}|\d{8})([A-Z])$/.exec(cleanDni(value))
  if (!match) return false
  const [, number, letter] = match
  const digits = (NIE_PREFIX[number[0]] ?? number[0]) + number.slice(1)
  return LETTERS[Number(digits) % 23] === letter
}
