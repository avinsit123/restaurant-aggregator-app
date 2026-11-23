import { afterEach, describe, expect, it, vi } from 'vitest'
import { getApproximateLocation, roundCoordinate } from './location'

function stubGeolocation(getCurrentPosition: Geolocation['getCurrentPosition']) {
  vi.stubGlobal('navigator', { ...navigator, geolocation: { getCurrentPosition } })
}

afterEach(() => {
  vi.unstubAllGlobals()
  vi.useRealTimers()
})

describe('roundCoordinate', () => {
  it.each([
    [47.62049, 47.62],
    [-122.32118, -122.321],
    [0.0004, 0],
  ])('rounds %s to %s', (value, expected) => {
    expect(roundCoordinate(value)).toBe(expected)
  })
})

describe('getApproximateLocation', () => {
  it('returns rounded coordinates when allowed', async () => {
    stubGeolocation((success) => success({ coords: { latitude: 47.62049, longitude: -122.32118 } } as GeolocationPosition))

    await expect(getApproximateLocation()).resolves.toEqual({ kind: 'found', coords: { lat: 47.62, lng: -122.321 } })
  })

  it('reports blocked when the user denies permission', async () => {
    stubGeolocation((_success, failure) =>
      failure?.({ code: 1, PERMISSION_DENIED: 1, POSITION_UNAVAILABLE: 2, TIMEOUT: 3, message: 'denied' } as GeolocationPositionError),
    )

    await expect(getApproximateLocation()).resolves.toEqual({ kind: 'blocked' })
  })

  it('gives up after 10 seconds when the prompt is ignored', async () => {
    vi.useFakeTimers()
    stubGeolocation(() => {})

    const result = getApproximateLocation()
    vi.advanceTimersByTime(10_000)

    await expect(result).resolves.toEqual({ kind: 'unavailable' })
  })

  it('reports unavailable when the browser has no geolocation', async () => {
    vi.stubGlobal('navigator', {})
    await expect(getApproximateLocation()).resolves.toEqual({ kind: 'unavailable' })
  })
})
