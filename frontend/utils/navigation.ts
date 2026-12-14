export interface NavItem {
  key: string
  to: string
  labelKey: string
  /** Shorter label for the mobile tab bar */
  shortKey?: string
}

// Only entries the user can actually use (permissions are enforced by the API too).
// Admin-only screens will get their entry here when they exist (e.g. Grups).
export function navItemsFor(_role?: 'normal' | 'admin'): NavItem[] {
  const items: NavItem[] = [
    { key: 'members', to: '/membres', labelKey: 'nav.members', shortKey: 'nav.membersShort' },
    { key: 'profile', to: '/perfil', labelKey: 'nav.profile' },
  ]
  return items
}

export const PUBLIC_ROUTES = ['/login', '/recuperar', '/nova-contrasenya']
