import { beforeEach, describe, expect, it } from 'vitest'
import type { SearchResponse } from '../api/types'
import ramenFixture from '../test/fixtures/ramenNoLocation.json'
import {
  getHistoryEntry,
  getRecentSearches,
  hashForEntry,
  MAX_HISTORY_ENTRIES,
  parseEntryIdFromHash,
  readHistory,
  saveHistoryEntry,
  type SearchHistoryEntry,
} from './searchHistory'

const ramen = ramenFixture as SearchResponse

function makeEntry(entryId: string, searchId: string, refinedWith: string | null = null): SearchHistoryEntry {
  return {
    entryId,
    searchId,
    response: { ...ramen, search_id: searchId },
    refinedWith,
    lastRequest: refinedWith ? { type: 'refine', message: refinedWith } : { type: 'search', query: 'ramen' },
  }
}

beforeEach(() => {
  window.sessionStorage.clear()
})

describe('searchHistory', () => {
  it('round-trips entry IDs through URL hashes', () => {
    const hash = hashForEntry('abc-123:0')
    expect(hash).toBe('#s=abc-123%3A0')
    expect(parseEntryIdFromHash(hash)).toBe('abc-123:0')
    expect(parseEntryIdFromHash('')).toBeNull()
    expect(parseEntryIdFromHash('#')).toBeNull()
    expect(parseEntryIdFromHash('#other=1')).toBeNull()
  })

  it('saves and retrieves snapshots from sessionStorage', () => {
    const entry = makeEntry('s1:0', 's1')
    saveHistoryEntry(entry)

    expect(readHistory()).toEqual([entry])
    expect(getHistoryEntry('s1:0')).toEqual(entry)
    expect(getHistoryEntry('missing')).toBeNull()
  })

  it('never stores photos, which Google forbids and whose URLs expire', () => {
    const entry = makeEntry('s1:0', 's1')
    const [first] = entry.response.results
    const photo = { url: 'https://lh3.example/image' }
    entry.response = { ...entry.response, results: [{ ...first, restaurant: { ...first.restaurant, photo } }] }

    saveHistoryEntry(entry)

    expect(JSON.stringify(window.sessionStorage)).not.toContain(photo.url)
    expect(getHistoryEntry('s1:0')?.response.results[0].restaurant.name).toBe(first.restaurant.name)
  })

  it('caps stored entries at MAX_HISTORY_ENTRIES keeping the newest', () => {
    for (let i = 0; i < MAX_HISTORY_ENTRIES + 3; i++) {
      saveHistoryEntry(makeEntry(`s${i}:0`, `s${i}`))
    }

    const stored = readHistory()
    expect(stored).toHaveLength(MAX_HISTORY_ENTRIES)
    expect(stored[0].entryId).toBe(`s${MAX_HISTORY_ENTRIES + 2}:0`)
    expect(getHistoryEntry('s0:0')).toBeNull()
  })

  it('deduplicates recent searches by searchId keeping the latest step', () => {
    saveHistoryEntry(makeEntry('s1:0', 's1'))
    saveHistoryEntry(makeEntry('s1:1', 's1', 'cheaper'))
    saveHistoryEntry(makeEntry('s2:0', 's2'))

    const recent = getRecentSearches(readHistory())
    expect(recent.map((e) => e.entryId)).toEqual(['s2:0', 's1:1'])
  })

  it('ignores corrupted sessionStorage data', () => {
    window.sessionStorage.setItem('restaurant_finder_search_history', '{not-json')
    expect(readHistory()).toEqual([])
  })
})
