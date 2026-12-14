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
// Admin-only screens will get their entry here when they exist (e.g. Grups).
export function navItemsFor(_role?: 'normal' | 'admin'): NavItem[] {
  return [
    { key: 'events', to: '/bolos', labelKey: 'nav.events', match: ['/bolos', '/reunions', '/crea'] },
    {
      key: 'calendar',
      to: '/calendari',
      labelKey: 'nav.calendar',
      shortKey: 'nav.calendarShort',
      match: ['/calendari'],
    },
    {
      key: 'members',
      to: '/membres',
      labelKey: 'nav.members',
      shortKey: 'nav.membersShort',
      match: ['/membres'],
    },
    { key: 'profile', to: '/perfil', labelKey: 'nav.profile', match: ['/perfil'] },
  ]
}

export const isNavActive = (item: NavItem, path: string) =>
  item.match.some((prefix) => path === prefix || path.startsWith(`${prefix}/`))

export const PUBLIC_ROUTES = ['/login', '/recuperar', '/nova-contrasenya']
