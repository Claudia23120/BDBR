const VOWEL = /^[aeiouàèéíòóú]/i

/** "de Jordi" / "d'Anna": Catalan elides "de" before a vowel. */
export const deName = (name: string) => (VOWEL.test(name.trim()) ? `d'${name}` : `de ${name}`)

/** "Anna P." for tight spaces like calendar cells. */
export const shortName = (first: string, last: string) =>
  last.trim() ? `${first} ${last.trim()[0].toUpperCase()}.` : first
