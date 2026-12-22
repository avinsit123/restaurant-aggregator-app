import type { SearchResponse } from '../api/types'
import type { SentRequest } from '../state/searchReducer'

const STORAGE_KEY = 'restaurant_finder_search_history'
const HASH_PREFIX = '#s='
export const MAX_HISTORY_ENTRIES = 10
export const MAX_RECENT_DISPLAY = 5

// Cached snapshot of a completed search or refinement.
// User GPS coords live only in App's in-memory ref and are never stored here.
export type SearchHistoryEntry = {
  entryId: string
  searchId: string
  response: SearchResponse
  refinedWith: string | null
  lastRequest: SentRequest | null
}

export function hashForEntry(entryId: string): string {
  return `${HASH_PREFIX}${encodeURIComponent(entryId)}`
}

export function parseEntryIdFromHash(hash: string): string | null {
  if (!hash.startsWith(HASH_PREFIX)) {
    return null
  }
  const raw = hash.slice(HASH_PREFIX.length)
  if (!raw) {
    return null
  }
  try {
    return decodeURIComponent(raw)
  } catch {
    return null
  }
}

export function readHistory(): SearchHistoryEntry[] {
  try {
    const raw = window.sessionStorage.getItem(STORAGE_KEY)
    if (!raw) {
      return []
    }
    const parsed: unknown = JSON.parse(raw)
    if (!Array.isArray(parsed)) {
      return []
    }
    return parsed.filter(isHistoryEntry)
  } catch {
    return []
  }
}

export function getHistoryEntry(entryId: string): SearchHistoryEntry | null {
  return readHistory().find((entry) => entry.entryId === entryId) ?? null
}

// Google forbids storing photos, and their URLs expire, so restored results fall back to the icon
function withoutPhotos(entry: SearchHistoryEntry): SearchHistoryEntry {
  const results = entry.response.results.map((item) => ({
    ...item,
    restaurant: { ...item.restaurant, photo: undefined },
  }))
  return { ...entry, response: { ...entry.response, results } }
}

export function saveHistoryEntry(entry: SearchHistoryEntry): SearchHistoryEntry[] {
  const existing = readHistory().filter((item) => item.entryId !== entry.entryId)
  const next = [withoutPhotos(entry), ...existing].slice(0, MAX_HISTORY_ENTRIES)
  try {
    window.sessionStorage.setItem(STORAGE_KEY, JSON.stringify(next))
  } catch {
    // Ignore storage quota or privacy-mode failures; in-app state still works
  }
  return next
}

// Show the latest snapshot per distinct search thread so refinements don't crowd the list
export function getRecentSearches(entries: SearchHistoryEntry[], limit = MAX_RECENT_DISPLAY): SearchHistoryEntry[] {
  const seen = new Set<string>()
  const recent: SearchHistoryEntry[] = []
  for (const entry of entries) {
    if (seen.has(entry.searchId)) {
      continue
    }
    seen.add(entry.searchId)
    recent.push(entry)
    if (recent.length >= limit) {
      break
    }
  }
  return recent
}

function isHistoryEntry(value: unknown): value is SearchHistoryEntry {
  if (typeof value !== 'object' || value === null) {
    return false
  }
  const candidate = value as Record<string, unknown>
  return (
    typeof candidate.entryId === 'string' &&
    typeof candidate.searchId === 'string' &&
    typeof candidate.response === 'object' &&
    candidate.response !== null &&
    (candidate.refinedWith === null || typeof candidate.refinedWith === 'string')
  )
}
