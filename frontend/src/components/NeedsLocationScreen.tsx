type NeedsLocationScreenProps = {
  query: string
  onNewSearch: () => void
}

// Step 5 stand-in: step 6 adds the place box and "Use my location"
export function NeedsLocationScreen({ query, onNewSearch }: NeedsLocationScreenProps) {
  return (
    <main className="mx-auto max-w-[600px] px-4 pt-14 pb-16">
      <section className="flex flex-col gap-4 rounded-3xl border border-brand-line bg-brand-tint px-7 py-8">
        <h1 className="text-3xl font-extrabold tracking-tight">Where should I look?</h1>
        <p className="text-zinc-700">“{query}” doesn't name a place, and we don't have your location.</p>
        <button type="button" onClick={onNewSearch} className="min-h-12 self-start rounded-xl bg-brand px-5.5 font-bold text-white hover:bg-brand-dark">
          Search again with a place
        </button>
      </section>
    </main>
  )
}
