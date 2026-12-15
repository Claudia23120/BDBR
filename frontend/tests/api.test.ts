import { describe, expect, it } from 'vitest'

import { resolveApiBase } from '../utils/api'

describe('resolveApiBase', () => {
  it('keeps localhost while developing on localhost', () => {
    expect(resolveApiBase('http://localhost:8000', 'localhost')).toBe('http://localhost:8000')
    expect(resolveApiBase('https://localhost:8000', '127.0.0.1')).toBe('https://localhost:8000')
  })

  it('never sends a published site to the visitor\'s own computer', () => {
    for (const leftover of ['http://localhost:8000', 'https://localhost:8000', 'http://127.0.0.1:8000']) {
      expect(resolveApiBase(leftover, 'bdbr.vercel.app')).toBe('/api')
    }
  })

  it('respects a real address or a relative path', () => {
    expect(resolveApiBase('/api', 'bdbr.vercel.app')).toBe('/api')
    expect(resolveApiBase('https://api.example.org', 'bdbr.vercel.app')).toBe('https://api.example.org')
  })
})
