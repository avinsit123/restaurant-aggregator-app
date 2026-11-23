import type { SearchResponse } from '../api/types'
import { Attribution } from './Attribution'
import { RefineBar } from './RefineBar'
import { ResultCard } from './ResultCard'
import { ResultsHeader } from './ResultsHeader'

type ResultsScreenProps = {
  response: SearchResponse
  refinedWith: string | null
  onRefine: (message: string) => void
}

export function ResultsScreen({ response, refinedWith, onRefine }: ResultsScreenProps) {
  const hasResults = response.results.length > 0

  return (
    <main className="mx-auto flex max-w-[760px] flex-col gap-5 px-4 pt-8 pb-12">
      {/* A new response object means new results, so focus moves to the heading again after each refinement */}
      <ResultsHeader interpretedQuery={response.interpreted_query} assumptions={response.assumptions} focusKey={response} />
      {refinedWith && (
        <p className="rounded-[10px] bg-blue-50 px-3.5 py-2.5 text-sm text-blue-900">Updated for “{refinedWith}”.</p>
      )}
      {hasResults ? (
        <ol className="flex flex-col gap-3.5">
          {response.results.map((item, index) => (
            <li key={item.restaurant.id}>
              <ResultCard item={item} rank={index + 1} />
            </li>
          ))}
        </ol>
      ) : (
        <div className="rounded-2xl border border-stone-200/70 bg-white p-5">
          <p className="font-bold">No places matched</p>
          <p className="text-sm text-stone-600">Refine below: try a nearby neighborhood, or drop one of your requirements.</p>
        </div>
      )}
      <RefineBar onRefine={onRefine} />
      {hasResults && <Attribution />}
    </main>
  )
}
