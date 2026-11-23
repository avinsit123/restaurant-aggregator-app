import type { Coords } from '../api/types'

// Long enough to answer the permission prompt; after that the search goes ahead without a location
const TIMEOUT_MS = 10_000
// A position up to 10 minutes old is fine for finding restaurants
const MAX_AGE_MS = 10 * 60 * 1000

export type LocationResult = { kind: 'found'; coords: Coords } | { kind: 'blocked' } | { kind: 'unavailable' }

// About 100 m: the server rounds again, but precise coordinates never leave the browser
export function roundCoordinate(value: number): number {
  return Math.round(value * 1000) / 1000
}

export function getApproximateLocation(): Promise<LocationResult> {
  if (!('geolocation' in navigator)) {
    return Promise.resolve({ kind: 'unavailable' })
  }

  return new Promise((resolve) => {
    // The browser's own timeout only starts after permission is given, so an ignored prompt needs this one
    const timer = setTimeout(() => resolve({ kind: 'unavailable' }), TIMEOUT_MS)

    navigator.geolocation.getCurrentPosition(
      (position) => {
        clearTimeout(timer)
        resolve({
          kind: 'found',
          coords: { lat: roundCoordinate(position.coords.latitude), lng: roundCoordinate(position.coords.longitude) },
        })
      },
      (error) => {
        clearTimeout(timer)
        resolve({ kind: error.code === error.PERMISSION_DENIED ? 'blocked' : 'unavailable' })
      },
      { enableHighAccuracy: false, timeout: TIMEOUT_MS, maximumAge: MAX_AGE_MS },
    )
  })
}
