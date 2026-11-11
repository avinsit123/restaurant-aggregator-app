import { Chip } from './Chip'

type ResultsHeaderProps = {
  interpretedQuery: string
  assumptions: string[]
}

export function ResultsHeader({ interpretedQuery, assumptions }: ResultsHeaderProps) {
  return (
    <section aria-labelledby="interpreted-query" className="flex flex-col gap-2.5">
      <p className="text-[13px] font-bold tracking-wider text-brand-dark uppercase">Looking for</p>
      <h2 id="interpreted-query" className="text-[28px] leading-tight font-extrabold tracking-tight">
        {interpretedQuery}
      </h2>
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
