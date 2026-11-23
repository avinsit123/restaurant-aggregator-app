const SKELETON_CARDS = 3

type LoadingStateProps = {
  label: string
  phase: 'locating' | 'searching'
}

// The API doesn't stream progress, so this promises nothing beyond the typical wait
export function LoadingState({ label, phase }: LoadingStateProps) {
  return (
    <main className="mx-auto flex max-w-[760px] flex-col gap-6 px-4 pt-10 pb-16">
      <div role="status" className="flex items-center gap-3.5 rounded-2xl border border-brand-line bg-brand-tint p-5">
        <svg className="size-[30px] shrink-0 animate-spin motion-reduce:animate-none" viewBox="0 0 24 24" fill="none" strokeWidth="2.5" aria-hidden="true">
          <circle cx="12" cy="12" r="9" className="stroke-brand-line" />
          <path d="M21 12a9 9 0 0 0-9-9" className="stroke-brand" strokeLinecap="round" />
        </svg>
        <div className="flex min-w-0 flex-col gap-0.5">
          {phase === 'locating' ? (
            <>
              <p className="font-bold">Getting your location…</p>
              <p className="text-sm text-stone-700">
                Your browser may ask for permission. Without it, we still search the place you named.
              </p>
            </>
          ) : (
            <>
              <p className="font-bold break-words">Finding places for “{label}”</p>
              <p className="text-sm text-stone-700">
                Searching Google and checking each place against what you asked. This usually takes 10–25 seconds.
              </p>
            </>
          )}
        </div>
      </div>
      {Array.from({ length: SKELETON_CARDS }, (_, index) => (
        <div key={index} aria-hidden="true" className="flex animate-pulse gap-3.5 rounded-2xl border border-stone-200/70 bg-white p-5 motion-reduce:animate-none">
          <div className="size-13 shrink-0 rounded-[14px] bg-brand-tint" />
          <div className="flex flex-1 flex-col gap-2.5">
            <div className="h-4 w-[45%] rounded-md bg-stone-200" />
            <div className="h-3 w-[70%] rounded-md bg-stone-100" />
            <div className="h-3 w-[90%] rounded-md bg-stone-100" />
          </div>
        </div>
      ))}
    </main>
  )
}
