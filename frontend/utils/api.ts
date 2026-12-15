const LOCAL = /^(localhost|127\.\d+\.\d+\.\d+|\[::1\])$/

const isLocalAddress = (url: string) => {
  try {
    return LOCAL.test(new URL(url).hostname)
  } catch {
    return false
  }
}

/**
 * Where to send API calls.
 *
 * A published site can never reach "localhost": that is the visitor's own computer.
 * If the configured address points there (a leftover from the local .env), use the
 * same-domain "/api" of the Vercel deployment instead of timing out.
 */
export function resolveApiBase(configured: string, pageHostname: string): string {
  if (isLocalAddress(configured) && !LOCAL.test(pageHostname)) return '/api'
  return configured
}
