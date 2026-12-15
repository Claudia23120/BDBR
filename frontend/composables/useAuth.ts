import type { Session } from '@supabase/supabase-js'

export interface Me {
  id: string
  email: string
  first_name: string
  last_name: string
  phone: string | null
  dni: string | null
  birth_date: string | null
  show_birthday: boolean
  member_type: 'titular' | 'supporter'
  role: 'normal' | 'admin'
  position: string | null
  joined_at: string | null
  emergency_contact_name: string | null
  emergency_contact_phone: string | null
  notify_bolos: boolean
  notify_meetings: boolean
  notify_rehearsals: boolean
  push_bolos: boolean
  push_meetings: boolean
  push_rehearsals: boolean
  is_music_director: boolean
}

export function useAuth() {
  const { $supabase } = useNuxtApp()
  const api = useApi()
  const session = useState<Session | null>('session')
  const me = useState<Me | null>('me', () => null)

  async function loadMe(): Promise<boolean> {
    try {
      me.value = await api<Me>('/me')
      return true
    } catch {
      // Inactive account, no profile or invalid token: never keep a half-open session.
      await signOut()
      return false
    }
  }

  async function signIn(email: string, password: string): Promise<boolean> {
    const { error } = await $supabase.auth.signInWithPassword({ email, password })
    if (error) return false
    return loadMe()
  }

  async function signOut() {
    await $supabase.auth.signOut()
    me.value = null
  }

  return { session, me, loadMe, signIn, signOut, isAdmin: computed(() => me.value?.role === 'admin') }
}
