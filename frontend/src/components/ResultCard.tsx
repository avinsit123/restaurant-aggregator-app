import { useState, type ReactNode } from 'react'
import type { ResultItem } from '../api/types'
import { cuisineTileClass } from '../lib/cuisine'
import {
  capitalizeFirst,
  formatCount,
  formatDistance,
  formatMetaLine,
  formatRating,
  openStatus,
  phoneHref,
  type OpenStatus,
} from '../lib/format'
import { Chip } from './Chip'
import { GlobeIcon, PhoneIcon, PinIcon, StarIcon, UtensilsIcon } from './icons'
import { PlacePhoto } from './PlacePhoto'

const OPEN_TONE_CLASS: Record<OpenStatus['tone'], string> = {
  open: 'text-green-700',
  closed: 'text-red-700',
  unknown: 'text-stone-600',
}

type ResultCardProps = {
  item: ResultItem
  rank: number
  selected?: boolean
  onMouseEnter?: () => void
  onMouseLeave?: () => void
}

// Facts come from Google (restaurant.*); why, matched and caveats are the model's judgment
export function ResultCard({ item, rank, selected = false, onMouseEnter, onMouseLeave }: ResultCardProps) {
  const { restaurant, why, matched, caveats } = item
  const [photoFailed, setPhotoFailed] = useState(false)
  const photo = photoFailed ? null : restaurant.photo
  const metaLine = formatMetaLine(restaurant.primary_type, restaurant.price_tier, restaurant.price_range)
  const open = openStatus(restaurant.open_now)
  const borderClass = selected ? 'border-brand-line ring-2 ring-brand/35' : 'border-stone-200/70'

  return (
    <article
      onMouseEnter={onMouseEnter}
      onMouseLeave={onMouseLeave}
      className={`flex flex-col gap-3.5 rounded-2xl border bg-white p-5 shadow-[0_1px_2px_rgba(68,40,20,0.05),0_8px_24px_-16px_rgba(68,40,20,0.18)] transition-shadow ${borderClass}`}
    >
      {photo && <PlacePhoto photo={photo} placeName={restaurant.name} onError={() => setPhotoFailed(true)} />}

      <div className="flex items-start gap-3.5">
        {!photo && (
          <div className={`flex size-13 shrink-0 items-center justify-center rounded-[14px] ${cuisineTileClass(restaurant.primary_type)}`}>
            <UtensilsIcon className="size-[22px]" />
          </div>
        )}
        <div className="flex min-w-0 flex-1 flex-col gap-1">
          <div className="flex flex-wrap items-baseline gap-2">
            <span className="rounded-full bg-brand px-2.5 py-px text-[13px] font-bold text-white">#{rank}</span>
            <h3 className="text-[19px] font-bold tracking-tight break-words">{restaurant.name}</h3>
          </div>
          {metaLine && <p className="text-sm text-stone-600">{metaLine}</p>}
          <div className="flex flex-wrap items-center gap-x-4 gap-y-1.5 text-sm">
            {restaurant.rating != null && (
              <span className="inline-flex items-center gap-1">
                <StarIcon className="size-4 text-amber-700" />
                <strong className="font-semibold">{formatRating(restaurant.rating)}</strong>
                {restaurant.rating_count != null && (
                  <span className="text-stone-600">({formatCount(restaurant.rating_count)})</span>
                )}
              </span>
            )}
            {restaurant.distance_from_user_miles != null && (
              <span className="inline-flex items-center gap-1 text-zinc-700">
                <PinIcon className="size-4" />
                {formatDistance(restaurant.distance_from_user_miles)}
              </span>
            )}
            <span className="inline-flex flex-wrap items-center gap-x-1.5">
              <span className={`font-semibold ${OPEN_TONE_CLASS[open.tone]}`}>{open.label}</span>
              {restaurant.today_hours && <span className="text-stone-600">{restaurant.today_hours}</span>}
            </span>
          </div>
          {restaurant.address && <p className="text-[13px] text-stone-600">{restaurant.address}</p>}
          {(restaurant.phone || restaurant.reservable) && (
            <div className="flex flex-wrap items-center gap-x-3 text-[13px]">
              {restaurant.phone && (
                <a
                  href={phoneHref(restaurant.phone)}
                  aria-label={`Call ${restaurant.phone}`}
                  className="inline-flex min-h-11 items-center gap-1.5 font-medium text-brand-dark no-underline hover:underline"
                >
                  <PhoneIcon className="size-4" />
                  {restaurant.phone}
                </a>
              )}
              {restaurant.reservable && <span className="text-stone-600">Takes reservations</span>}
            </div>
          )}
        </div>
      </div>

      <p className="text-[15px] text-zinc-800">{why}</p>

      {(matched.length > 0 || caveats.length > 0) && (
        <ul className="flex flex-wrap gap-1.5">
          {/* Model text can repeat and these lists never reorder, so position is a safe key */}
          {matched.map((text, index) => (
            <li key={`matched-${index}`}>
              <Chip kind="matched">{capitalizeFirst(text)}</Chip>
            </li>
          ))}
          {caveats.map((text, index) => (
            <li key={`caveat-${index}`}>
              <Chip kind="caveat">{capitalizeFirst(text)}</Chip>
            </li>
          ))}
        </ul>
      )}

      <div className="flex flex-wrap gap-2 border-t border-stone-100 pt-3">
        {restaurant.maps_url && (
          <ActionLink href={restaurant.maps_url} primary icon={<PinIcon className="size-4" />}>
            Directions
          </ActionLink>
        )}
        {restaurant.website && (
          <ActionLink href={restaurant.website} icon={<GlobeIcon className="size-4" />}>
            Website
          </ActionLink>
        )}
      </div>
    </article>
  )
}

type ActionLinkProps = {
  href: string
  icon: ReactNode
  primary?: boolean
  children: ReactNode
}

function ActionLink({ href, icon, primary = false, children }: ActionLinkProps) {
  const opensNewTab = href.startsWith('http')
  const look = primary
    ? 'border-brand-line bg-brand-tint font-semibold text-brand-dark hover:bg-brand-line/40'
    : 'border-stone-200 font-medium text-zinc-800 hover:bg-stone-50'

  return (
    <a
      href={href}
      // noopener stops the opened page from controlling this tab; noreferrer hides our URL from it
      {...(opensNewTab && { target: '_blank', rel: 'noopener noreferrer' })}
      className={`inline-flex min-h-11 items-center gap-1.5 rounded-[10px] border px-3.5 text-sm no-underline ${look}`}
    >
      {icon}
      {children}
    </a>
  )
}
