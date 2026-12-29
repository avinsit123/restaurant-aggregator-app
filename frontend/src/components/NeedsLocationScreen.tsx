import { useState, type FormEvent } from 'react'
import { useFocusOnChange } from '../lib/useFocusOnChange'
import { PinIcon } from './icons'

const MAX_PLACE_LENGTH = 200

type NeedsLocationScreenProps = {
  query: string
  onPlace: (place: string) => void
  // Resolves false when the browser gives no location, so this screen can explain why
  onUseLocation: () => Promise<boolean>
}

export function NeedsLocationScreen({ query, onPlace, onUseLocation }: NeedsLocationScreenProps) {
  const [place, setPlace] = useState('')
  const [locating, setLocating] = useState(false)
  const [locationFailed, setLocationFailed] = useState(false)
  const headingRef = useFocusOnChange<HTMLHeadingElement>(query)

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const trimmed = place.trim()
    if (trimmed) {
      onPlace(trimmed)
    }
  }

  async function handleUseLocation() {
    setLocating(true)
    setLocationFailed(false)
    const found = await onUseLocation()
    // On success App moves to the loading screen and this component is gone
    if (!found) {
      setLocating(false)
      setLocationFailed(true)
    }
  }

  return (
    <main className="mx-auto max-w-[600px] px-4 pt-14 pb-16">
      <section className="flex flex-col gap-5 rounded-3xl border border-brand-line bg-brand-tint px-5 py-8 sm:px-7">
        <span className="flex size-12 items-center justify-center rounded-[14px] bg-brand text-white">
          <PinIcon className="size-6" />
        </span>
        <div className="flex flex-col gap-2">
          <h1 ref={headingRef} tabIndex={-1} className="text-3xl font-extrabold tracking-tight outline-none">
            Where should I look?
          </h1>
          <p className="break-words text-zinc-700">“{query}” doesn't name a place, and we don't have your location.</p>
        </div>

        <form onSubmit={handleSubmit} className="flex flex-col gap-2">
          <label htmlFor="place" className="text-sm font-semibold">
            Neighborhood or city
          </label>
          <div className="flex flex-wrap gap-2">
            <input
              id="place"
              type="text"
              value={place}
              maxLength={MAX_PLACE_LENGTH}
              onChange={(event) => setPlace(event.target.value)}
              placeholder="e.g. Brooklyn, New York"
              className="min-h-12 min-w-0 flex-[1_1_240px] rounded-xl border border-brand-line bg-white px-4 outline-none placeholder:text-stone-500 focus:border-brand"
            />
            <button type="submit" className="min-h-12 w-full rounded-xl bg-brand px-5.5 font-bold text-white hover:bg-brand-dark sm:w-auto">
              Search here
            </button>
          </div>
        </form>

        <div className="flex items-center gap-3 text-[13px] text-stone-600" aria-hidden="true">
          <div className="h-px flex-1 bg-brand-line" />
          or
          <div className="h-px flex-1 bg-brand-line" />
        </div>

        <button
          type="button"
          onClick={handleUseLocation}
          disabled={locating}
          className="inline-flex min-h-12 items-center justify-center gap-2 rounded-xl border border-brand-line bg-white px-5.5 font-bold text-brand-dark hover:bg-brand-tint disabled:opacity-60"
        >
          <PinIcon className="size-[18px]" />
          {locating ? 'Getting your location…' : 'Use my location'}
        </button>
        {locationFailed && (
          <p role="alert" className="text-sm font-medium text-amber-800">
            Your browser didn't share a location. If you blocked it earlier, allow location for this site in your browser's
            site settings, or type a place above.
          </p>
        )}
        <p className="text-[13px] text-stone-600">
          Your browser asks you first. We only use your approximate location, and your exact location never leaves your browser.
        </p>
      </section>
    </main>
  )
}
