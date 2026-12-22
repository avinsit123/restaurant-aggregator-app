import type { PhotoView } from '../api/types'

type PlacePhotoProps = {
  photo: PhotoView
  placeName: string
  onError: () => void
}

// Google requires crediting the author and linking to the photo on Google Maps wherever it is shown
export function PlacePhoto({ photo, placeName, onError }: PlacePhotoProps) {
  return (
    <figure className="flex flex-col gap-1.5">
      <img
        src={photo.url}
        alt={`Photo of ${placeName}`}
        loading="lazy"
        referrerPolicy="no-referrer"
        onError={onError}
        className="h-44 w-full rounded-xl bg-stone-100 object-cover"
      />
      <figcaption className="flex flex-wrap items-center justify-between gap-x-3 text-xs text-stone-600">
        {photo.author_name && <PhotoCredit photo={photo} name={photo.author_name} />}
        {photo.maps_url && <CaptionLink href={photo.maps_url}>View on Google Maps</CaptionLink>}
      </figcaption>
    </figure>
  )
}

function PhotoCredit({ photo, name }: { photo: PhotoView; name: string }) {
  return (
    <span className="inline-flex min-w-0 items-center gap-1.5">
      {photo.author_avatar_url && (
        <img src={photo.author_avatar_url} alt="" loading="lazy" referrerPolicy="no-referrer" className="size-5 rounded-full" />
      )}
      <span className="min-w-0 break-words">
        Photo: {photo.author_url ? <CaptionLink href={photo.author_url}>{name}</CaptionLink> : name}
      </span>
    </span>
  )
}

function CaptionLink({ href, children }: { href: string; children: string }) {
  return (
    <a href={href} target="_blank" rel="noopener noreferrer" className="text-stone-600 underline hover:text-zinc-900">
      {children}
    </a>
  )
}
