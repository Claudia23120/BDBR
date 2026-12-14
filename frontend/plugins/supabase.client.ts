import { createClient, type Session } from '@supabase/supabase-js'

// Supabase is used by the browser only for login / password flows.
// All data goes through our own API.
export default defineNuxtPlugin(async () => {
  const { public: config } = useRuntimeConfig()
  const supabase = createClient(config.supabaseUrl, config.supabaseAnonKey)
  const session = useState<Session | null>('session', () => null)

  // Also picks up the session from invitation / recovery links.
  const { data } = await supabase.auth.getSession()
  session.value = data.session

  supabase.auth.onAuthStateChange((event, next) => {
    session.value = next
    if (event === 'PASSWORD_RECOVERY') navigateTo('/nova-contrasenya')
  })

  return { provide: { supabase } }
})
