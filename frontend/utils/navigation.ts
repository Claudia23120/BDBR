export interface NavItem {
  key: string
  to: string
  labelKey: string
  /** Shorter label for the mobile tab bar */
  shortKey?: string
  /** Paths that keep this entry highlighted (e.g. detail pages) */
  match: string[]
}

// Only entries the user can actually use (permissions are enforced by the API too).
export function navItemsFor(role?: 'normal' | 'admin'): NavItem[] {
  const items: NavItem[] = [
    { key: 'events', to: '/bolos', labelKey: 'nav.events', match: ['/bolos', '/reunions', '/crea'] },
    {
      key: 'calendar',
      to: '/calendari',
      labelKey: 'nav.calendar',
      shortKey: 'nav.calendarShort',
      match: ['/calendari'],
    },
    { key: 'rehearsals', to: '/assajos', labelKey: 'nav.rehearsals', match: ['/assajos'] },
    {
      key: 'members',
      to: '/membres',
      labelKey: 'nav.members',
      shortKey: 'nav.membersShort',
      match: ['/membres'],
    },
    { key: 'profile', to: '/perfil', labelKey: 'nav.profile', match: ['/perfil'] },
  ]
  // Only the junta manages groups; the API enforces it too
  if (role === 'admin') {
    items.splice(4, 0, { key: 'groups', to: '/grups', labelKey: 'nav.groups', match: ['/grups'] })
  }
  return items
}

export const isNavActive = (item: NavItem, path: string) =>
  item.match.some((prefix) => path === prefix || path.startsWith(`${prefix}/`))

export const PUBLIC_ROUTES = ['/login', '/recuperar', '/nova-contrasenya']
