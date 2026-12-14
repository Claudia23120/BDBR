import { describe, expect, it } from 'vitest'

import { deName, shortName } from '../utils/names'

describe('names', () => {
  it('elides "de" before vowels', () => {
    expect(deName('Anna Puig')).toBe("d'Anna Puig")
    expect(deName('Èlia Mas')).toBe("d'Èlia Mas")
    expect(deName('Jordi Soler')).toBe('de Jordi Soler')
  })

  it('shortens the surname to an initial', () => {
    expect(shortName('Anna', 'puig')).toBe('Anna P.')
    expect(shortName('Anna', '')).toBe('Anna')
  })
})
