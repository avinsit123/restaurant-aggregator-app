import { describe, expect, it } from 'vitest'
import {
  capitalizeFirst,
  formatCount,
  formatDistance,
  formatMetaLine,
  formatPriceTier,
  formatRating,
  openStatus,
  phoneHref,
} from './format'

describe('formatPriceTier', () => {
  it.each([
    [1, '$'],
    [2, '$$'],
    [4, '$$$$'],
    [0, null],
    [null, null],
    [undefined, null],
  ])('tier %s shows %s', (tier, expected) => {
    expect(formatPriceTier(tier)).toBe(expected)
  })
})

describe('formatMetaLine', () => {
  it.each([
    ['Ramen Restaurant', 2, '$ 20-30', 'Ramen Restaurant · $$ · $ 20-30'],
    ['Ramen Restaurant', 2, null, 'Ramen Restaurant · $$'],
    [null, null, '$20–30', '$20–30'],
    [undefined, undefined, undefined, ''],
  ])('%s, %s, %s gives "%s"', (type, tier, range, expected) => {
    expect(formatMetaLine(type, tier, range)).toBe(expected)
  })
})

describe('number formatting', () => {
  it.each([
    [4.6, '4.6'],
    [4, '4.0'],
    [4.25, '4.3'],
  ])('rating %s shows %s', (rating, expected) => {
    expect(formatRating(rating)).toBe(expected)
  })

  it.each([
    [15, '15'],
    [1487, '1,487'],
    [12345, '12,345'],
  ])('count %s shows %s', (count, expected) => {
    expect(formatCount(count)).toBe(expected)
  })

  it('appends the unit to distances', () => {
    expect(formatDistance(0.4)).toBe('0.4 mi away')
  })
})

describe('openStatus', () => {
  it.each([
    [true, 'Open now', 'open'],
    [false, 'Closed', 'closed'],
    [null, 'Hours unknown', 'unknown'],
    [undefined, 'Hours unknown', 'unknown'],
  ])('open_now %s shows "%s"', (openNow, label, tone) => {
    expect(openStatus(openNow)).toEqual({ label, tone })
  })
})

describe('text helpers', () => {
  it.each([
    ['ramen', 'Ramen'],
    ['Capitol Hill location', 'Capitol Hill location'],
    ['', ''],
  ])('capitalizes "%s" as "%s"', (text, expected) => {
    expect(capitalizeFirst(text)).toBe(expected)
  })

  it.each([
    ['(206) 568-7669', 'tel:2065687669'],
    ['+1 206-555-0142', 'tel:+12065550142'],
  ])('dials %s via %s', (phone, expected) => {
    expect(phoneHref(phone)).toBe(expected)
  })
})
