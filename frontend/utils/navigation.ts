export interface NavItem {
  key: string
  to: string
  labelKey: string
  /** Shorter label for the mobile tab bar */
  shortKey?: string
}

// Only entries the user can actually use. Permissions are enforced by the API too.
export function navItemsFor(role: 'normal' | 'admin' | undefined): NavItem[] {
  const items: NavItem[] = [
    { key: 'members', to: '/membres', labelKey: 'nav.members', shortKey: 'nav.membersShort' },
    { key: 'profile', to: '/perfil', labelKey: 'nav.profile' },
  ]
  if (role === 'admin') items.push({ key: 'users', to: '/admin/usuaris', labelKey: 'nav.users' })
  return items
}

export const PUBLIC_ROUTES = ['/login', '/recuperar', '/nova-contrasenya']
