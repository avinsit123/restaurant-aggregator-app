import type { ReactNode } from 'react'
import { CheckIcon, QuestionIcon } from './icons'

type ChipKind = 'matched' | 'caveat' | 'neutral'

// Matched and caveat differ in icon, border style and screen-reader text too, never by color alone.
// Neutral chips hold whole sentences (assumptions), which look squashed in a pill when they wrap.
const STYLES: Record<ChipKind, string> = {
  matched: 'rounded-full bg-blue-50 text-blue-700 border-transparent',
  caveat: 'rounded-full bg-amber-50 text-amber-800 border-dashed border-amber-500',
  neutral: 'rounded-lg bg-white text-zinc-700 border-stone-200',
}

const SCREEN_READER_PREFIX: Record<ChipKind, string | null> = {
  matched: 'Matched: ',
  caveat: 'Not confirmed: ',
  neutral: null,
}

type ChipProps = {
  kind: ChipKind
  children: ReactNode
}

export function Chip({ kind, children }: ChipProps) {
  const prefix = SCREEN_READER_PREFIX[kind]

  return (
    <span className={`inline-flex items-center gap-1 border px-2.5 py-0.5 text-[13px] font-medium ${STYLES[kind]}`}>
      {kind === 'matched' && <CheckIcon className="size-3.5" />}
      {kind === 'caveat' && <QuestionIcon className="size-3.5" />}
      {prefix && <span className="sr-only">{prefix}</span>}
      {children}
    </span>
  )
}
