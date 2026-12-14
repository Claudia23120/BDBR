import { describe, expect, it } from 'vitest'

import { cleanDni, isValidDni } from '../utils/dni'

describe('isValidDni', () => {
  it('accepts valid DNIs and NIEs, however they are typed', () => {
    for (const ok of ['12345678Z', '12345678-z', ' 1234 5678 Z ', 'X1234567L', 'y1234567x']) {
      expect(isValidDni(ok)).toBe(true)
    }
  })

  it('rejects wrong control letters and malformed values', () => {
    for (const bad of ['12345678A', '1234567Z', '123456789', 'X1234567A', 'W1234567L', '']) {
      expect(isValidDni(bad)).toBe(false)
    }
  })

  it('cleans for display', () => {
    expect(cleanDni(' 1234-5678 z')).toBe('12345678Z')
  })
})
