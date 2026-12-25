import { describe, expect, it } from 'vitest'
import type { SearchResponse } from '../api/types'
import needsLocationFixture from '../test/fixtures/needsLocation.json'
import ramenFixture from '../test/fixtures/ramenWithLocation.json'
import {
  EXPIRED_ERROR,
  GENERIC_ERROR,
  RATE_LIMIT_ERROR,
  initialState,
  searchReducer,
  type SearchAction,
  type SearchState,
} from './searchReducer'

const ramen = ramenFixture as SearchResponse
const needsLocation = needsLocationFixture as SearchResponse

// Runs a sequence of actions from the initial state, the way the app would dispatch them
function run(...actions: SearchAction[]): SearchState {
  return actions.reduce(searchReducer, initialState)
}

const searchRamen: SearchAction = { type: 'requestStarted', request: { type: 'search', query: 'ramen in Capitol Hill' } }

describe('searchReducer', () => {
  it('starts on the home screen with no search', () => {
    expect(initialState.screen).toEqual({ kind: 'home' })
    expect(initialState.searchId).toBeNull()
  })

  it('shows loading with the query while a search runs', () => {
    const state = run(searchRamen)

    expect(state.screen).toEqual({ kind: 'loading', label: 'ramen in Capitol Hill', phase: 'searching' })
    expect(state.lastRequest).toEqual({ type: 'search', query: 'ramen in Capitol Hill' })
  })

  it('shows a locating phase while the browser asks for permission', () => {
    const state = run({ type: 'locating', query: 'tacos near me' })
    expect(state.screen).toEqual({ kind: 'loading', label: 'tacos near me', phase: 'locating' })
  })

  it('shows results and keeps the search id for refinements', () => {
    const state = run(searchRamen, { type: 'requestSucceeded', response: ramen })

    expect(state.screen).toEqual({ kind: 'results', response: ramen, refinedWith: null })
    expect(state.searchId).toBe(ramen.search_id)
  })

  it('asks where to look when the API needs a location', () => {
    const state = run(
      { type: 'requestStarted', request: { type: 'search', query: 'cheap tacos near me' } },
      { type: 'requestSucceeded', response: needsLocation },
    )

    expect(state.screen).toEqual({ kind: 'needs_location', response: needsLocation, query: 'cheap tacos near me' })
    expect(state.searchId).toBe(needsLocation.search_id)
  })

  it('marks results as refined and keeps the same search id', () => {
    const state = run(
      searchRamen,
      { type: 'requestSucceeded', response: ramen },
      { type: 'requestStarted', request: { type: 'refine', message: 'cheaper' } },
    )
    expect(state.searchId).toBe(ramen.search_id)

    const refined = searchReducer(state, { type: 'requestSucceeded', response: ramen })
    expect(refined.screen).toEqual({ kind: 'results', response: ramen, refinedWith: 'cheaper' })
  })

  it('forgets the old search id when a new search starts', () => {
    const state = run(searchRamen, { type: 'requestSucceeded', response: ramen }, searchRamen)
    expect(state.searchId).toBeNull()
  })

  it.each([
    [500, GENERIC_ERROR, false],
    [502, GENERIC_ERROR, false],
    [504, GENERIC_ERROR, false],
    [0, GENERIC_ERROR, false],
    [422, GENERIC_ERROR, false],
    [429, RATE_LIMIT_ERROR, false],
    [404, EXPIRED_ERROR, true],
  ])('maps a %i failure to "%s" (expired: %s)', (status, message, expired) => {
    const state = run(searchRamen, { type: 'requestFailed', status })

    expect(state.screen).toEqual({ kind: 'error', message, expired })
    expect(state.lastRequest).toEqual(searchRamen.request)
  })

  it('returns to a clean home screen on new search', () => {
    const state = run(searchRamen, { type: 'requestSucceeded', response: ramen }, { type: 'newSearch' })
    expect(state).toEqual(initialState)
  })

  it('restores a cached search snapshot without losing search id or last request', () => {
    const restored = run({
      type: 'restore',
      searchId: ramen.search_id,
      response: ramen,
      refinedWith: 'cheaper',
      lastRequest: { type: 'refine', message: 'cheaper' },
    })

    expect(restored.screen).toEqual({ kind: 'results', response: ramen, refinedWith: 'cheaper' })
    expect(restored.searchId).toBe(ramen.search_id)
    expect(restored.lastRequest).toEqual({ type: 'refine', message: 'cheaper' })
  })
})
