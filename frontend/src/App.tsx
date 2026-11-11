import { useState } from 'react'
import { startSearch } from './api/client'
import type { SearchResponse } from './api/types'
import { HomeScreen } from './components/HomeScreen'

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
        {request.kind === 'done' && (
          <pre className="overflow-x-auto rounded-xl border border-stone-200 bg-white p-4 text-xs">
            {JSON.stringify(request.response, null, 2)}
          </pre>
        )}
      </section>
    </div>
  )
}

export default App
