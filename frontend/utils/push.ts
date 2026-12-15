/** The browser wants the server's public key as bytes, the server gives it as base64url. */
export function urlBase64ToUint8Array(value: string): Uint8Array<ArrayBuffer> {
  const padded = (value + '='.repeat((4 - (value.length % 4)) % 4)).replace(/-/g, '+').replace(/_/g, '/')
  const raw = atob(padded)
  const bytes = new Uint8Array(new ArrayBuffer(raw.length))
  for (let i = 0; i < raw.length; i++) bytes[i] = raw.charCodeAt(i)
  return bytes
}

export type PushState =
  | 'checking'
  | 'unavailable' // the server has no VAPID keys
  | 'needsInstall' // iPhone/iPad: only works once the web is on the home screen
  | 'unsupported'
  | 'blocked' // the member denied the permission in the browser
  | 'off'
  | 'on'

export function isIos(userAgent: string, maxTouchPoints = 0): boolean {
  return /iPhone|iPad|iPod/.test(userAgent) || (/Macintosh/.test(userAgent) && maxTouchPoints > 1)
}
