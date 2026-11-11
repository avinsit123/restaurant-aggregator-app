import { Logo } from './Logo'
import { SearchBar } from './SearchBar'

type HomeScreenProps = {
  onSearch: (query: string) => void
  disabled?: boolean
}

export function HomeScreen({ onSearch, disabled = false }: HomeScreenProps) {
  return (
    <main className="mx-auto flex max-w-[880px] flex-col items-center gap-7 px-4 pt-12 pb-16">
      <section className="flex w-full flex-col items-center gap-7 rounded-[28px] border border-brand-line bg-brand-tint px-4 pt-14 pb-12 sm:px-6">
        <Logo size="large" />
        <h1 className="max-w-[640px] text-center text-4xl leading-[1.1] font-extrabold tracking-tight sm:text-[44px]">
          Find a place that fits what you <span className="text-brand">actually</span> asked for
        </h1>
        <SearchBar onSearch={onSearch} disabled={disabled} />
      </section>
      <p className="max-w-[460px] text-center text-[13px] text-stone-600">
        When you first search, your browser asks once for your location so we can find places near you and show
        distances. It is rounded to about 100 m and never stored.
      </p>
    </main>
  )
}
