import { describe, expect, it } from 'vitest'
import { cuisineTileClass } from './cuisine'

describe('cuisineTileClass', () => {
  it.each([
    ['Ramen Restaurant', 'bg-orange-100 text-orange-800'],
    ['Japanese Restaurant', 'bg-pink-100 text-pink-800'],
    ['Izakaya', 'bg-violet-100 text-violet-800'],
    ['Coffee Shop', 'bg-sky-100 text-sky-800'],
    ['Steak House', 'bg-orange-100 text-orange-800'],
    [null, 'bg-orange-100 text-orange-800'],
  ])('%s gets %s', (primaryType, expected) => {
    expect(cuisineTileClass(primaryType)).toBe(expected)
  })

  it('takes the first matching group when a type fits several', () => {
    expect(cuisineTileClass('Ramen & Izakaya')).toBe('bg-orange-100 text-orange-800')
  })
})
