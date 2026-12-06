import { useReducer, useRef } from 'react'
import { ApiError, refineSearch, startSearch } from './api/client'
import type { Coords, SearchResponse } from './api/types'
import { ErrorState } from './components/ErrorState'
import { Header } from './components/Header'
import { HomeScreen } from './components/HomeScreen'
import { LoadingState } from './components/LoadingState'
import { NeedsLocationScreen } from './components/NeedsLocationScreen'
import { ResultsScreen } from './components/ResultsScreen'
import { getApproximateLocation } from './lib/location'
import { initialState, searchReducer, type Screen, type SentRequest } from './state/searchReducer'

// Asked once per tab, on the first search; kept in memory only, never in storage
type UserLocation = { asked: boolean; coords: Coords | null }

function App() {
  const [state, dispatch] = useReducer(searchReducer, initialState)
  // Counts requests, so an answer that arrives after "New search" or a newer request is ignored
  const latestRequest = useRef(0)
  const userLocation = useRef<UserLocation>({ asked: false, coords: null })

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
      }
    } catch (error) {
      if (isCurrent()) {
        dispatch({ type: 'requestFailed', status: error instanceof ApiError ? error.status : 0 })
      }
    }
  }

  function newSearch() {
    latestRequest.current++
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
        return <HomeScreen onSearch={(query) => send({ type: 'search', query })} />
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
        return <ErrorState message={screen.message} expired={screen.expired} onRetry={retry} onNewSearch={newSearch} />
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
