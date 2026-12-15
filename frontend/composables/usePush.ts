import type { PushState } from '~/utils/push'

// Web Push for this device: asks for permission, subscribes and tells the server.
export function usePush() {
  const api = useApi()
  const state = useState<PushState>('push-state', () => 'checking')
  const busy = ref(false)

  const standalone = () =>
    window.matchMedia('(display-mode: standalone)').matches || (navigator as any).standalone === true

  async function registration() {
    return navigator.serviceWorker.register('/sw.js')
  }

  async function refresh() {
    try {
      const { public_key } = await api<{ public_key: string }>('/push/config')
      if (!public_key) return (state.value = 'unavailable')
      if (isIos(navigator.userAgent, navigator.maxTouchPoints) && !standalone())
        return (state.value = 'needsInstall')
      if (!('serviceWorker' in navigator) || !('PushManager' in window) || !('Notification' in window))
        return (state.value = 'unsupported')
      if (Notification.permission === 'denied') return (state.value = 'blocked')
      const existing = await (await registration()).pushManager.getSubscription()
      state.value = existing && Notification.permission === 'granted' ? 'on' : 'off'
    } catch {
      state.value = 'unsupported'
    }
  }

  async function enable() {
    busy.value = true
    try {
      const { public_key } = await api<{ public_key: string }>('/push/config')
      if ((await Notification.requestPermission()) !== 'granted') return refresh()
      const reg = await registration()
      await navigator.serviceWorker.ready
      const sub =
        (await reg.pushManager.getSubscription()) ??
        (await reg.pushManager.subscribe({
          userVisibleOnly: true,
          applicationServerKey: urlBase64ToUint8Array(public_key),
        }))
      await api('/push/subscription', { method: 'PUT', body: sub.toJSON() })
      state.value = 'on'
    } catch {
      await refresh()
      throw new Error('push-failed')
    } finally {
      busy.value = false
    }
  }

  async function disable() {
    busy.value = true
    try {
      const sub = await (await registration()).pushManager.getSubscription()
      if (sub) {
        await api('/push/subscription', { method: 'DELETE', body: { endpoint: sub.endpoint } })
        await sub.unsubscribe()
      }
      state.value = 'off'
    } catch {
      await refresh()
      throw new Error('push-failed')
    } finally {
      busy.value = false
    }
  }

  return { state, busy, refresh, enable, disable }
}
