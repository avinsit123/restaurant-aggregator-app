import { useState, type FormEvent } from 'react'

const MAX_MESSAGE_LENGTH = 300

type RefineBarProps = {
  // Missing on searches saved in this tab before the API returned suggestions
  suggestions?: string[]
  onRefine: (message: string) => void
}

export function RefineBar({ suggestions = [], onRefine }: RefineBarProps) {
  const [message, setMessage] = useState('')

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const trimmed = message.trim()
    if (trimmed) {
      onRefine(trimmed)
    }
  }

  return (
    <section aria-labelledby="refine-heading" className="mt-2 flex flex-col gap-3 rounded-2xl border border-brand-line bg-brand-tint p-5.5">
      <h2 id="refine-heading" className="text-lg font-bold">
        Not quite right? Refine these results
      </h2>
      <form onSubmit={handleSubmit} className="flex flex-wrap gap-2">
        <label htmlFor="refine" className="sr-only">
          Refinement
        </label>
        <input
          id="refine"
          type="text"
          value={message}
          maxLength={MAX_MESSAGE_LENGTH}
          onChange={(event) => setMessage(event.target.value)}
          placeholder="e.g. cheaper, with outdoor seating, closer to downtown"
          className="min-h-12 min-w-0 flex-[1_1_280px] rounded-xl border border-brand-line bg-white px-4 outline-none placeholder:text-stone-500 focus:border-brand"
        />
        <button type="submit" className="min-h-12 w-full rounded-xl bg-brand px-5.5 font-bold text-white hover:bg-brand-dark sm:w-auto">
          Refine
        </button>
      </form>
      {suggestions.length > 0 && (
        <div className="flex flex-wrap gap-2">
          {suggestions.map((suggestion) => (
            <button
              key={suggestion}
              type="button"
              onClick={() => onRefine(suggestion)}
              className="min-h-11 rounded-full border border-brand-line bg-white px-3.5 text-sm font-medium text-brand-dark hover:bg-brand-tint"
            >
              {suggestion}
            </button>
          ))}
        </div>
      )}
    </section>
  )
}
