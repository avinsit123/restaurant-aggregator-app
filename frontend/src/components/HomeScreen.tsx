import type { SearchHistoryEntry } from '../lib/searchHistory'
import { Logo } from './Logo'
import { SearchBar } from './SearchBar'

type HomeScreenProps = {
  onSearch: (query: string) => void
  recentSearches?: SearchHistoryEntry[]
  onOpenRecent?: (entry: SearchHistoryEntry) => void
}

export function HomeScreen({ onSearch, recentSearches = [], onOpenRecent }: HomeScreenProps) {
  return (
    <main className="mx-auto flex max-w-[880px] flex-col items-center gap-7 px-4 pt-12 pb-16">
      <section className="flex w-full flex-col items-center gap-7 rounded-[28px] border border-brand-line bg-brand-tint px-4 pt-14 pb-12 sm:px-6">
        <Logo size="large" />
        <h1 className="max-w-[640px] text-center text-4xl leading-[1.1] font-extrabold tracking-tight sm:text-[44px]">
          Find a place that fits what you <span className="text-brand">actually</span> asked for
        </h1>
        <SearchBar onSearch={onSearch} />
      </section>
      {recentSearches.length > 0 && onOpenRecent && (
        <section aria-label="Recent searches" className="flex w-full max-w-[640px] flex-col gap-2.5">
          <h2 className="text-xs font-semibold tracking-wide text-stone-500 uppercase">Recent searches</h2>
          <div className="flex flex-wrap gap-2">
            {recentSearches.map((entry) => (
              <button
                key={entry.entryId}
                type="button"
                onClick={() => onOpenRecent(entry)}
                className="inline-flex min-h-10 items-center rounded-full border border-stone-200 bg-white px-3.5 text-sm font-medium text-stone-700 hover:border-brand-line hover:bg-brand-tint hover:text-brand-dark"
              >
                {entry.response.interpreted_query}
              </button>
            ))}
          </div>
        </section>
      )}
      <p className="max-w-[460px] text-center text-[13px] text-stone-600">
        When you first search, your browser asks once for your location so we can find places near you and show
        distances. We only use your approximate location, and your exact location never leaves your browser.
      </p>
    </main>
  )
}
