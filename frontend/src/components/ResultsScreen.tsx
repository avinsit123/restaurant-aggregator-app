import { useRef, useState } from 'react'
import type { Coords, SearchResponse } from '../api/types'
import { Attribution } from './Attribution'
import { PinIcon } from './icons'
import { RefineBar } from './RefineBar'
import { ResultCard } from './ResultCard'
import { ResultsHeader } from './ResultsHeader'
import { ResultsMap } from './ResultsMap'

type ResultsScreenProps = {
  response: SearchResponse
  refinedWith: string | null
  userCoords: Coords | null
  onRefine: (message: string) => void
}

export function ResultsScreen({ response, refinedWith, userCoords, onRefine }: ResultsScreenProps) {
  const [selectedId, setSelectedId] = useState<string | null>(null)
  const [hoveredId, setHoveredId] = useState<string | null>(null)
  const [showMobileMap, setShowMobileMap] = useState(false)
  const cardRefs = useRef<Map<string, HTMLLIElement>>(new Map())

  const hasResults = response.results.length > 0
  const hasMapPoints = response.results.some((item) => item.restaurant.coords != null)
  const activeId = hoveredId ?? selectedId

  function handlePinSelect(id: string) {
    setSelectedId(id)
    cardRefs.current.get(id)?.scrollIntoView?.({ behavior: 'smooth', block: 'nearest' })
  }

  return (
    <main className={`mx-auto flex flex-col gap-5 px-4 pt-8 pb-12 ${hasMapPoints ? 'max-w-[1120px]' : 'max-w-[760px]'}`}>
      {/* A new response object means new results, so focus moves to the heading again after each refinement */}
      <ResultsHeader interpretedQuery={response.interpreted_query} assumptions={response.assumptions} focusKey={response} />
      {refinedWith && (
        <p className="rounded-[10px] bg-blue-50 px-3.5 py-2.5 text-sm text-blue-900">Updated for “{refinedWith}”.</p>
      )}
      {hasMapPoints && (
        <div className="lg:hidden">
          <button
            type="button"
            onClick={() => setShowMobileMap((open) => !open)}
            aria-expanded={showMobileMap}
            className="inline-flex min-h-11 items-center gap-1.5 rounded-[10px] border border-brand-line bg-brand-tint px-3.5 text-sm font-semibold text-brand-dark hover:bg-brand-line/40"
          >
            <PinIcon className="size-4" />
            {showMobileMap ? 'Hide map' : 'Show map'}
          </button>
        </div>
      )}
      <div className={hasMapPoints ? 'flex flex-col gap-5 lg:grid lg:grid-cols-[minmax(0,680px)_1fr] lg:items-start lg:gap-6' : 'flex flex-col gap-5'}>
        {hasMapPoints && (
          <div className={`${showMobileMap ? 'block h-64' : 'hidden'} lg:sticky lg:top-6 lg:order-2 lg:block lg:h-[calc(100vh-5rem)]`}>
            <ResultsMap
              results={response.results}
              userCoords={userCoords}
              activeId={activeId}
              onSelect={handlePinSelect}
              visible={showMobileMap}
            />
          </div>
        )}
        <div className="flex flex-col gap-5 lg:order-1">
          {hasResults ? (
            <ol className="flex flex-col gap-3.5">
              {response.results.map((item, index) => {
                const { id } = item.restaurant
                return (
                  <li
                    key={id}
                    ref={(node) => {
                      if (node) cardRefs.current.set(id, node)
                      else cardRefs.current.delete(id)
                    }}
                  >
                    <ResultCard
                      item={item}
                      rank={index + 1}
                      selected={selectedId === id}
                      onMouseEnter={() => setHoveredId(id)}
                      onMouseLeave={() => setHoveredId((current) => (current === id ? null : current))}
                    />
                  </li>
                )
              })}
            </ol>
          ) : (
            <div className="rounded-2xl border border-stone-200/70 bg-white p-5">
              <p className="font-bold">No places matched</p>
              <p className="text-sm text-stone-600">Refine below: try a nearby neighborhood, or drop one of your requirements.</p>
            </div>
          )}
          <RefineBar suggestions={response.suggested_refinements} onRefine={onRefine} />
          {hasResults && <Attribution />}
        </div>
      </div>
    </main>
  )
}
