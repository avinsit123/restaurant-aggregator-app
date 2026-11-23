import type { SearchResponse } from '../api/types'
import { Attribution } from './Attribution'
import { ResultCard } from './ResultCard'
import { ResultsHeader } from './ResultsHeader'

type ResultsScreenProps = {
  response: SearchResponse
  refinedWith: string | null
}

export function ResultsScreen({ response, refinedWith }: ResultsScreenProps) {
  const hasResults = response.results.length > 0

  return (
    <main className="mx-auto flex max-w-[760px] flex-col gap-5 px-4 pt-8 pb-12">
      <ResultsHeader interpretedQuery={response.interpreted_query} assumptions={response.assumptions} />
      {refinedWith && (
        <p role="status" className="rounded-[10px] bg-blue-50 px-3.5 py-2.5 text-sm text-blue-900">
          Updated for “{refinedWith}”.
        </p>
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
          <p className="text-sm text-stone-600">Try a nearby neighborhood, or drop one of your requirements.</p>
        </div>
      )}
      {hasResults && <Attribution />}
    </main>
  )
}
