import { useEffect, useReducer, useRef, useState } from 'react'
import { ApiError, refineSearch, startSearch } from './api/client'
import type { Coords, SearchResponse } from './api/types'
import { ErrorState } from './components/ErrorState'
import { Header } from './components/Header'
import { HomeScreen } from './components/HomeScreen'
import { LoadingState } from './components/LoadingState'
import { NeedsLocationScreen } from './components/NeedsLocationScreen'
import { ResultsScreen } from './components/ResultsScreen'
import { getApproximateLocation } from './lib/location'
import {
  getHistoryEntry,
  getRecentSearches,
  hashForEntry,
  parseEntryIdFromHash,
  readHistory,
  saveHistoryEntry,
  type SearchHistoryEntry,
} from './lib/searchHistory'
import { GENERIC_ERROR, initialState, searchReducer, type Screen, type SearchState, type SentRequest } from './state/searchReducer'

// Asked once per tab, on the first search; kept in memory only, never in storage
type UserLocation = { asked: boolean; coords: Coords | null }

function loadInitialState(): SearchState {
  const entryId = parseEntryIdFromHash(window.location.hash)
  if (!entryId) {
    return initialState
  }
  const entry = getHistoryEntry(entryId)
  if (!entry) {
    return initialState
  }
  return {
    screen: { kind: 'results', response: entry.response, refinedWith: entry.refinedWith },
    searchId: entry.searchId,
    lastRequest: entry.lastRequest,
  }
}

function nextHistoryStep(entries: SearchHistoryEntry[]): number {
  let max = -1
  for (const entry of entries) {
    const step = Number(entry.entryId.split(':').pop())
    if (Number.isInteger(step) && step > max) {
      max = step
    }
  }
  return max + 1
}

function App() {
  const [state, dispatch] = useReducer(searchReducer, undefined, loadInitialState)
  const [historyEntries, setHistoryEntries] = useState<SearchHistoryEntry[]>(() => readHistory())
  // Counts requests, so an answer that arrives after "New search", Back, or a newer request is ignored
  const latestRequest = useRef(0)
  const userLocation = useRef<UserLocation>({ asked: false, coords: null })
  const historyStep = useRef(nextHistoryStep(historyEntries))

  useEffect(() => {
    function handlePopState() {
      // Cancel any in-flight request so it can't overwrite the screen the user navigated back to
      latestRequest.current++
      const entryId = parseEntryIdFromHash(window.location.hash)
      if (!entryId) {
        dispatch({ type: 'newSearch' })
        return
      }
      const entry = getHistoryEntry(entryId)
      if (!entry) {
        dispatch({ type: 'newSearch' })
        return
      }
      dispatch({
        type: 'restore',
        searchId: entry.searchId,
        response: entry.response,
        refinedWith: entry.refinedWith,
        lastRequest: entry.lastRequest,
      })
    }

    window.addEventListener('popstate', handlePopState)
    return () => window.removeEventListener('popstate', handlePopState)
  }, [])

  function openRecentSearch(entry: SearchHistoryEntry) {
    latestRequest.current++
    window.history.pushState(null, '', hashForEntry(entry.entryId))
    dispatch({
      type: 'restore',
      searchId: entry.searchId,
      response: entry.response,
      refinedWith: entry.refinedWith,
      lastRequest: entry.lastRequest,
    })
  }

  async function send(request: SentRequest) {
    const requestNumber = ++latestRequest.current
    const isCurrent = () => requestNumber === latestRequest.current

    if (request.type === 'search' && !userLocation.current.asked) {
      dispatch({ type: 'locating', query: request.query })
      const result = await getApproximateLocation()
      userLocation.current = { asked: true, coords: result.kind === 'found' ? result.coords : null }
      if (!isCurrent()) {
        return
      }
    }

    dispatch({ type: 'requestStarted', request })
    try {
      const response = await callApi(request, state.searchId, userLocation.current.coords)
      if (isCurrent()) {
        dispatch({ type: 'requestSucceeded', response })
        if (response.status === 'ok') {
          const step = historyStep.current++
          const entry: SearchHistoryEntry = {
            entryId: `${response.search_id}:${step}`,
            searchId: response.search_id,
            response,
            refinedWith: request.type === 'refine' ? request.message : null,
            lastRequest: request,
          }
          setHistoryEntries(saveHistoryEntry(entry))
          window.history.pushState(null, '', hashForEntry(entry.entryId))
        }
      }
    } catch (error) {
      if (isCurrent()) {
        const { status, message } = error instanceof ApiError ? error : new ApiError(0, GENERIC_ERROR)
        dispatch({ type: 'requestFailed', status, message })
      }
    }
  }

  function newSearch() {
    latestRequest.current++
    if (window.location.hash !== '' && window.location.hash !== '#') {
      window.history.pushState(null, '', '#')
    }
    dispatch({ type: 'newSearch' })
  }

  function retry() {
    if (state.lastRequest) {
      send(state.lastRequest)
    }
  }

  // "Use my location" asks again even if the first search was denied: the user chose to share it now
  async function shareMyLocation(): Promise<boolean> {
    const result = await getApproximateLocation()
    if (result.kind !== 'found') {
      return false
    }
    userLocation.current = { asked: true, coords: result.coords }
    send({ type: 'refine', message: 'near me' })
    return true
  }

  return (
    <div className="min-h-screen bg-page text-zinc-900">
      {state.screen.kind !== 'home' && <Header onNewSearch={newSearch} />}
      {renderScreen(state.screen)}
    </div>
  )

  function renderScreen(screen: Screen) {
    const refine = (message: string) => send({ type: 'refine', message })

    switch (screen.kind) {
      case 'home':
        return (
          <HomeScreen
            onSearch={(query) => send({ type: 'search', query })}
            recentSearches={getRecentSearches(historyEntries)}
            onOpenRecent={openRecentSearch}
          />
        )
      case 'loading':
        return <LoadingState label={screen.label} phase={screen.phase} />
      case 'results':
        return (
          <ResultsScreen
            response={screen.response}
            refinedWith={screen.refinedWith}
            userCoords={userLocation.current.coords}
            onRefine={refine}
          />
        )
      case 'needs_location':
        return <NeedsLocationScreen query={screen.query} onPlace={(place) => refine(`in ${place}`)} onUseLocation={shareMyLocation} />
      case 'error':
        return <ErrorState message={screen.message} canRetry={screen.canRetry} onRetry={retry} onNewSearch={newSearch} />
    }
  }
}

function callApi(request: SentRequest, searchId: string | null, coords: Coords | null): Promise<SearchResponse> {
  const location = coords ?? undefined
  if (request.type === 'search') {
    return startSearch(request.query, location)
  }
  if (!searchId) {
    // Refining needs a search to refine; treat it like an expired search
    return Promise.reject(new ApiError(404, 'No search to refine'))
  }
  return refineSearch(searchId, request.message, location)
}

export default App
