import type { SearchResponse } from '../api/types'

// Every screen the app can show; each variant carries only the data that screen needs
export type Screen =
  | { kind: 'home' }
  | { kind: 'loading'; label: string; phase: 'locating' | 'searching' }
  | { kind: 'results'; response: SearchResponse; refinedWith: string | null }
  | { kind: 'needs_location'; response: SearchResponse; query: string }
  | { kind: 'error'; message: string; canRetry: boolean }

// What was last sent to the API, so "Try again" can send it again
export type SentRequest = { type: 'search'; query: string } | { type: 'refine'; message: string }

export type SearchState = {
  screen: Screen
  searchId: string | null
  lastRequest: SentRequest | null
}

export type SearchAction =
  | { type: 'locating'; query: string }
  | { type: 'requestStarted'; request: SentRequest }
  | { type: 'requestSucceeded'; response: SearchResponse }
  | { type: 'requestFailed'; status: number; message: string }
  | { type: 'restore'; searchId: string; response: SearchResponse; refinedWith: string | null; lastRequest: SentRequest | null }
  | { type: 'newSearch' }

export const GENERIC_ERROR = 'Something went wrong. Please try again.'
export const EXPIRED_ERROR = 'This search has expired. Start a new search.'

export const initialState: SearchState = {
  screen: { kind: 'home' },
  searchId: null,
  lastRequest: null,
}

export function searchReducer(state: SearchState, action: SearchAction): SearchState {
  switch (action.type) {
    // The first search waits for the browser's permission prompt before it is sent
    case 'locating':
      return { ...state, screen: { kind: 'loading', label: action.query, phase: 'locating' } }

    case 'requestStarted':
      return {
        ...state,
        screen: { kind: 'loading', label: requestText(action.request), phase: 'searching' },
        // A new search starts a new thread on the server; a refinement continues the current one
        searchId: action.request.type === 'search' ? null : state.searchId,
        lastRequest: action.request,
      }

    case 'requestSucceeded': {
      const { response } = action
      const text = state.lastRequest ? requestText(state.lastRequest) : ''
      const screen: Screen =
        response.status === 'needs_location'
          ? { kind: 'needs_location', response, query: text }
          : { kind: 'results', response, refinedWith: state.lastRequest?.type === 'refine' ? text : null }
      return { ...state, screen, searchId: response.search_id }
    }

    case 'requestFailed': {
      // 404 only comes from refining a search whose thread is gone; retrying can't fix that
      const expired = action.status === 404
      if (expired) {
        return { ...state, screen: { kind: 'error', message: EXPIRED_ERROR, canRetry: false } }
      }
      // Our 429s say which limit was reached. Cloud Run can also send a 429 when it is briefly
      // overloaded; that one has no message of ours, and trying again can work
      if (action.status === 429 && action.message !== GENERIC_ERROR) {
        return { ...state, screen: { kind: 'error', message: action.message, canRetry: false } }
      }
      return { ...state, screen: { kind: 'error', message: GENERIC_ERROR, canRetry: true } }
    }

    case 'restore':
      return {
        screen: { kind: 'results', response: action.response, refinedWith: action.refinedWith },
        searchId: action.searchId,
        lastRequest: action.lastRequest,
      }

    case 'newSearch':
      return initialState

    default:
      return assertNever(action)
  }
}

function requestText(request: SentRequest): string {
  return request.type === 'search' ? request.query : request.message
}

// Compile-time check that every action type has a case: adding one without handling it fails the build
function assertNever(value: never): never {
  throw new Error(`Unhandled action: ${JSON.stringify(value)}`)
}
