type ErrorStateProps = {
  message: string
  canRetry: boolean
  onRetry: () => void
  onNewSearch: () => void
}

export function ErrorState({ message, canRetry, onRetry, onNewSearch }: ErrorStateProps) {
  return (
    <main className="mx-auto flex max-w-[560px] flex-col items-start gap-4 px-4 pt-[72px] pb-16">
      <div role="alert" className="flex w-full gap-3.5 rounded-2xl border border-amber-300 bg-amber-50 p-5">
        <svg className="size-6 shrink-0 text-amber-700" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
          <path d="M12 3 2 21h20z" />
          <path d="M12 10v5M12 18h.01" />
        </svg>
        <p className="text-lg font-bold">{message}</p>
      </div>
      <div className="flex flex-wrap gap-2">
        {/* Retrying an expired search or a reached limit would fail again, so only a new search is offered */}
        {canRetry && (
          <button type="button" onClick={onRetry} className="min-h-12 rounded-xl bg-brand px-5.5 font-bold text-white hover:bg-brand-dark">
            Try again
          </button>
        )}
        <button type="button" onClick={onNewSearch} className="min-h-12 rounded-xl border border-brand-line bg-white px-5.5 font-bold text-brand-dark hover:bg-brand-tint">
          Start a new search
        </button>
      </div>
    </main>
  )
}
