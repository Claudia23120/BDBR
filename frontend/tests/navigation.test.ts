import { describe, expect, it } from 'vitest'

import { PUBLIC_ROUTES, navItemsFor } from '../utils/navigation'

describe('navItemsFor', () => {
  it('hides admin entries from normal users', () => {
    const keys = navItemsFor('normal').map((i) => i.key)
    expect(keys).not.toContain('users')
    expect(navItemsFor(undefined).map((i) => i.key)).not.toContain('users')
  })

  it('shows user management to admins', () => {
    expect(navItemsFor('admin').map((i) => i.key)).toContain('users')
  })
})

describe('PUBLIC_ROUTES', () => {
  it('only exposes the auth pages', () => {
    expect(PUBLIC_ROUTES).toEqual(['/login', '/recuperar', '/nova-contrasenya'])
  })
})
