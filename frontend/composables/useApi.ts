import type { Session } from '@supabase/supabase-js'

// $fetch wrapper that sends the current Supabase access token to our API.
export function useApi() {
  const { public: config } = useRuntimeConfig()
  const session = useState<Session | null>('session')
  const base = resolveApiBase(config.apiBase, window.location.hostname)

  return <T>(path: string, options: Parameters<typeof $fetch>[1] = {}) =>
    $fetch<T>(`${base}${path}`, {
      ...options,
      headers: {
        ...(options.headers as Record<string, string> | undefined),
        Authorization: `Bearer ${session.value?.access_token ?? ''}`,
      },
    })
}
