import { describe, expect, it } from 'vitest'

import { PUBLIC_ROUTES, isNavActive, navItemsFor } from '../utils/navigation'

describe('navItemsFor', () => {
  it('lists the sections that exist, in order', () => {
    expect(navItemsFor('normal').map((i) => i.key)).toEqual([
      'events',
      'calendar',
      'rehearsals',
      'members',
      'profile',
    ])
  })

  it('shows Grups only to the junta', () => {
    expect(navItemsFor('admin').map((i) => i.key)).toEqual([
      'events',
      'calendar',
      'rehearsals',
      'members',
      'groups',
      'profile',
    ])
    expect(navItemsFor('normal').map((i) => i.key)).not.toContain('groups')
    expect(navItemsFor(undefined).map((i) => i.key)).not.toContain('groups')
  })
})

describe('isNavActive', () => {
  const events = navItemsFor()[0]

  it('highlights Bolos on detail, meeting and create pages', () => {
    for (const path of ['/bolos', '/bolos/abc', '/reunions/abc', '/crea']) {
      expect(isNavActive(events, path)).toBe(true)
    }
    expect(isNavActive(events, '/calendari')).toBe(false)
  })

  it('does not match on a shared string prefix', () => {
    expect(isNavActive(events, '/bolosfoo')).toBe(false)
  })
})

describe('PUBLIC_ROUTES', () => {
  it('only exposes the auth pages', () => {
    expect(PUBLIC_ROUTES).toEqual(['/login', '/recuperar', '/nova-contrasenya'])
  })
})
