import { useReducer, useRef } from 'react'
import { ApiError, refineSearch, startSearch } from './api/client'
import type { SearchResponse } from './api/types'
import { ErrorState } from './components/ErrorState'
import { Header } from './components/Header'
import { HomeScreen } from './components/HomeScreen'
import { LoadingState } from './components/LoadingState'
import { NeedsLocationScreen } from './components/NeedsLocationScreen'
import { ResultsScreen } from './components/ResultsScreen'
import { initialState, searchReducer, type Screen, type SentRequest } from './state/searchReducer'

function App() {
  const [state, dispatch] = useReducer(searchReducer, initialState)
  // Counts requests, so an answer that arrives after "New search" or a newer request is ignored
  const latestRequest = useRef(0)

  async function send(request: SentRequest) {
    const requestNumber = ++latestRequest.current
    dispatch({ type: 'requestStarted', request })
    try {
      const response = await callApi(request, state.searchId)
      if (requestNumber === latestRequest.current) {
        dispatch({ type: 'requestSucceeded', response })
      }
    } catch (error) {
      if (requestNumber === latestRequest.current) {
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

  return (
    <div className="min-h-screen bg-page text-zinc-900">
      {state.screen.kind !== 'home' && <Header onNewSearch={newSearch} />}
      {renderScreen(state.screen)}
    </div>
  )

  function renderScreen(screen: Screen) {
    switch (screen.kind) {
      case 'home':
        return <HomeScreen onSearch={(query) => send({ type: 'search', query })} />
      case 'loading':
        return <LoadingState label={screen.label} />
      case 'results':
        return <ResultsScreen response={screen.response} refinedWith={screen.refinedWith} />
      case 'needs_location':
        return <NeedsLocationScreen query={screen.query} onNewSearch={newSearch} />
      case 'error':
        return <ErrorState message={screen.message} expired={screen.expired} onRetry={retry} onNewSearch={newSearch} />
    }
  }
}

function callApi(request: SentRequest, searchId: string | null): Promise<SearchResponse> {
  if (request.type === 'search') {
    return startSearch(request.query)
  }
  if (!searchId) {
    // Refining needs a search to refine; treat it like an expired search
    return Promise.reject(new ApiError(404, 'No search to refine'))
  }
  return refineSearch(searchId, request.message)
}

export default App
