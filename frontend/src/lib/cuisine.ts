// Decorative icon tile colors picked from primary_type; the API has no color field.
// Kept apart from the meaning colors (blue matched, amber caveat, green open), and written out
// in full because Tailwind only generates classes it finds as complete strings.

type CuisineTile = {
  keywords: string[]
  className: string
}

const TILES: CuisineTile[] = [
  { keywords: ['ramen', 'noodle', 'pho', 'udon'], className: 'bg-orange-100 text-orange-800' },
  { keywords: ['japanese', 'sushi', 'korean', 'chinese', 'thai'], className: 'bg-pink-100 text-pink-800' },
  { keywords: ['izakaya', 'bar', 'pub', 'brewery'], className: 'bg-violet-100 text-violet-800' },
  { keywords: ['cafe', 'coffee', 'bakery', 'brunch', 'breakfast'], className: 'bg-sky-100 text-sky-800' },
]

const DEFAULT_TILE = 'bg-orange-100 text-orange-800'

export function cuisineTileClass(primaryType: string | null | undefined): string {
  const type = primaryType?.toLowerCase() ?? ''
  const tile = TILES.find((candidate) => candidate.keywords.some((keyword) => type.includes(keyword)))
  return tile?.className ?? DEFAULT_TILE
}
