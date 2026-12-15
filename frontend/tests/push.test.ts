import { describe, expect, it } from 'vitest'
import { isIos, urlBase64ToUint8Array } from '../utils/push'

describe('urlBase64ToUint8Array', () => {
  it('decodes the url-safe base64 of a VAPID key', () => {
    // 0xfb 0xff 0xfe in standard base64 is "+//+", in url-safe base64 "-__-"
    expect([...urlBase64ToUint8Array('-__-')]).toEqual([0xfb, 0xff, 0xfe])
  })

  it('accepts missing padding', () => {
    expect([...urlBase64ToUint8Array('QQ')]).toEqual([65])
    expect([...urlBase64ToUint8Array('QUI')]).toEqual([65, 66])
  })
})

describe('isIos', () => {
  it('recognises iPhone and iPad, also an iPad posing as a Mac', () => {
    expect(isIos('Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X)')).toBe(true)
    expect(isIos('Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7)', 5)).toBe(true)
  })

  it('leaves real desktops and Android alone', () => {
    expect(isIos('Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7)', 0)).toBe(false)
    expect(isIos('Mozilla/5.0 (Linux; Android 14)')).toBe(false)
  })
})
