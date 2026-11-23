import { SearchIcon } from './icons'
import { Logo } from './Logo'

type HeaderProps = {
  onNewSearch: () => void
}

export function Header({ onNewSearch }: HeaderProps) {
  return (
    <header className="border-b border-stone-200/70 bg-white">
      <div className="mx-auto flex max-w-[760px] flex-wrap items-center justify-between gap-3 px-4 py-2.5">
        <button type="button" onClick={onNewSearch} className="flex min-h-11 items-center rounded-lg" aria-label="Restaurant Finder, start a new search">
          <Logo />
        </button>
        <button
          type="button"
          onClick={onNewSearch}
          className="inline-flex min-h-11 items-center gap-1.5 rounded-full border border-brand-line bg-brand-tint px-4 text-sm font-semibold text-brand-dark hover:bg-brand-line/40"
        >
          <SearchIcon className="size-4" />
          New search
        </button>
      </div>
    </header>
  )
}
