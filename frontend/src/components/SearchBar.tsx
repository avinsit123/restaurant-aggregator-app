import { useState, type FormEvent } from 'react'
import { SearchIcon } from './icons'

// The API rejects longer queries with a 422, so the input stops the user first
const MAX_QUERY_LENGTH = 300

// Tailwind only generates classes it finds written out in full, so each color set is spelled out here
const EXAMPLES = [
  { query: 'ramen in Capitol Hill, open now', badge: '麺', badgeClass: 'bg-orange-100 text-orange-800', borderClass: 'border-orange-200' },
  { query: 'cheap tacos near me', badge: 'T', badgeClass: 'bg-pink-100 text-pink-800', borderClass: 'border-pink-200' },
  { query: 'quiet brunch for 6 in Fremont with vegan options', badge: 'B', badgeClass: 'bg-green-100 text-green-800', borderClass: 'border-green-200' },
]

type SearchBarProps = {
  onSearch: (query: string) => void
  disabled?: boolean
}

export function SearchBar({ onSearch, disabled = false }: SearchBarProps) {
  const [query, setQuery] = useState('')

  function submit(text: string) {
    const trimmed = text.trim()
    if (trimmed) {
      onSearch(trimmed)
    }
  }

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    // Without this the browser would reload the page, its default for a submitted form
    event.preventDefault()
    submit(query)
  }

  function pickExample(example: string) {
    setQuery(example)
    submit(example)
  }

  return (
    <div className="flex w-full flex-col items-center gap-7">
      <form onSubmit={handleSubmit} className="flex w-full max-w-[680px] flex-wrap gap-2">
        <label htmlFor="query" className="sr-only">
          What are you looking for?
        </label>
        <div className="flex min-h-14 flex-[1_1_320px] items-center gap-2.5 rounded-full border-2 border-brand-line bg-white px-[18px] shadow-[0_6px_20px_-10px_var(--color-brand)] focus-within:border-brand">
          <SearchIcon className="size-5 shrink-0 text-brand" />
          <input
            id="query"
            type="text"
            value={query}
            maxLength={MAX_QUERY_LENGTH}
            onChange={(event) => setQuery(event.target.value)}
            placeholder="e.g. quiet ramen spot in Capitol Hill, open now"
            disabled={disabled}
            className="min-w-0 flex-1 bg-transparent text-[17px] outline-none placeholder:text-stone-500"
          />
        </div>
        <button
          type="submit"
          disabled={disabled}
          className="min-h-14 w-full rounded-full bg-brand px-7 sm:w-auto font-bold text-white hover:bg-brand-dark focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-blue-700 disabled:opacity-60"
        >
          Search
        </button>
      </form>

      <div className="flex flex-col items-center gap-2.5">
        <p className="text-sm font-medium text-stone-600">Try one of these</p>
        <div className="flex flex-wrap justify-center gap-2">
          {EXAMPLES.map((example) => (
            <button
              key={example.query}
              type="button"
              disabled={disabled}
              onClick={() => pickExample(example.query)}
              className={`inline-flex min-h-11 items-center gap-2 rounded-full border bg-white py-0 pr-4 pl-2 text-sm text-zinc-800 hover:bg-stone-50 disabled:opacity-60 ${example.borderClass}`}
            >
              <span className={`flex size-7 items-center justify-center rounded-full text-xs font-bold ${example.badgeClass}`} aria-hidden="true">
                {example.badge}
              </span>
              {example.query}
            </button>
          ))}
        </div>
      </div>
    </div>
  )
}
