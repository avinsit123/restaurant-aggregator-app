import { useState } from 'react'
import { startSearch } from './api/client'
import type { SearchResponse } from './api/types'
import { Attribution } from './components/Attribution'
import { HomeScreen } from './components/HomeScreen'
import { ResultCard } from './components/ResultCard'
import { ResultsHeader } from './components/ResultsHeader'

// Temporary until step 5's state machine: one search, shown as raw JSON
type RequestState =
  | { kind: 'idle' }
  | { kind: 'loading'; query: string }
  | { kind: 'done'; response: SearchResponse }
  | { kind: 'failed'; message: string }

function App() {
  const [request, setRequest] = useState<RequestState>({ kind: 'idle' })

  async function handleSearch(query: string) {
    setRequest({ kind: 'loading', query })
    try {
      const response = await startSearch(query)
      setRequest({ kind: 'done', response })
    } catch (error) {
      setRequest({ kind: 'failed', message: error instanceof Error ? error.message : String(error) })
    }
  }

  return (
    <div className="min-h-screen bg-page text-zinc-900">
      <HomeScreen onSearch={handleSearch} disabled={request.kind === 'loading'} />
      <section className="mx-auto max-w-[880px] px-4 pb-16">
        {request.kind === 'loading' && (
          <p role="status" className="text-center text-sm text-stone-600">
            Searching for “{request.query}”… usually 10–25 seconds.
          </p>
        )}
        {request.kind === 'failed' && (
          <p role="alert" className="text-center text-sm font-semibold text-red-700">
            {request.message}
          </p>
        )}
        {request.kind === 'done' && <SearchResults response={request.response} />}
      </section>
    </div>
  )
}

// Temporary until step 5 gives results their own screen
function SearchResults({ response }: { response: SearchResponse }) {
  return (
    <div className="mx-auto flex max-w-[760px] flex-col gap-5">
      <ResultsHeader interpretedQuery={response.interpreted_query} assumptions={response.assumptions} />
      {response.status === 'needs_location' && (
        <p className="text-sm text-stone-600">This search needs a place; the “Where should I look?” screen comes in step 6.</p>
      )}
      <ol className="flex flex-col gap-3.5">
        {response.results.map((item, index) => (
          <li key={item.restaurant.id}>
            <ResultCard item={item} rank={index + 1} />
          </li>
        ))}
      </ol>
      {response.results.length > 0 && <Attribution />}
    </div>
  )
}

export default App
