import { useFocusOnChange } from '../lib/useFocusOnChange'
import { Chip } from './Chip'

type ResultsHeaderProps = {
  interpretedQuery: string
  assumptions: string[]
  focusKey: unknown
}

export function ResultsHeader({ interpretedQuery, assumptions, focusKey }: ResultsHeaderProps) {
  const headingRef = useFocusOnChange<HTMLHeadingElement>(focusKey)

  return (
    <section aria-labelledby="interpreted-query" className="flex flex-col gap-2.5">
      <p className="text-[13px] font-bold tracking-wider text-brand-dark uppercase">Looking for</p>
      <h1 id="interpreted-query" ref={headingRef} tabIndex={-1} className="text-[28px] leading-tight font-extrabold tracking-tight outline-none">
        {interpretedQuery}
      </h1>
      {assumptions.length > 0 && (
        <div className="flex flex-wrap items-center gap-1.5">
          <span className="text-[13px] text-stone-600">Assumed:</span>
          {assumptions.map((assumption, index) => (
            <Chip key={index} kind="neutral">
              {assumption}
            </Chip>
          ))}
        </div>
      )}
    </section>
  )
}
