// Display rules for API fields. Every input may be null or missing, so every helper accepts that.

export type OpenStatus = {
  label: string
  tone: 'open' | 'closed' | 'unknown'
}

export function formatPriceTier(tier: number | null | undefined): string | null {
  if (tier == null || tier < 1) {
    return null
  }
  return '$'.repeat(tier)
}

// "Ramen Restaurant · $$ · $20-30", skipping whatever is missing
export function formatMetaLine(
  primaryType: string | null | undefined,
  priceTier: number | null | undefined,
  priceRange: string | null | undefined,
): string {
  return [primaryType, formatPriceTier(priceTier), priceRange].filter(Boolean).join(' · ')
}

export function formatRating(rating: number): string {
  return rating.toFixed(1)
}

export function formatCount(count: number): string {
  return count.toLocaleString('en-US')
}

export function formatDistance(miles: number): string {
  return `${miles} mi away`
}

export function openStatus(openNow: boolean | null | undefined): OpenStatus {
  if (openNow === true) {
    return { label: 'Open now', tone: 'open' }
  }
  if (openNow === false) {
    return { label: 'Closed', tone: 'closed' }
  }
  return { label: 'Hours unknown', tone: 'unknown' }
}

// The model sends chips in mixed case ("ramen", "Capitol Hill")
export function capitalizeFirst(text: string): string {
  return text.charAt(0).toUpperCase() + text.slice(1)
}

// "(206) 568-7669" -> "tel:2065687669"
export function phoneHref(phone: string): string {
  return `tel:${phone.replace(/[^\d+]/g, '')}`
}
