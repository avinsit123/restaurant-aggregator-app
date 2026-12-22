import { fireEvent, render, screen, within } from '@testing-library/react'
import { describe, expect, it } from 'vitest'
import type { ResultItem, SearchResponse } from '../api/types'
import ramenNoLocation from '../test/fixtures/ramenNoLocation.json'
import ramenWithLocation from '../test/fixtures/ramenWithLocation.json'
import { ResultCard } from './ResultCard'

// Real responses from the live API, captured 2026-11-11
const withLocation = ramenWithLocation as SearchResponse
const noLocation = ramenNoLocation as SearchResponse

function renderCard(item: ResultItem, rank = 1) {
  render(<ResultCard item={item} rank={rank} />)
  return screen.getByRole('article')
}

function withRestaurant(item: ResultItem, changes: Partial<ResultItem['restaurant']>): ResultItem {
  return { ...item, restaurant: { ...item.restaurant, ...changes } }
}

describe('ResultCard', () => {
  const first = withLocation.results[0]

  it('shows the facts from Google', () => {
    const card = renderCard(first, 1)

    expect(within(card).getByRole('heading', { name: first.restaurant.name })).toBeInTheDocument()
    expect(within(card).getByText('#1')).toBeInTheDocument()
    expect(within(card).getByText('Ramen Restaurant · $$ · $ 20-30')).toBeInTheDocument()
    expect(within(card).getByText(first.restaurant.address!)).toBeInTheDocument()
    expect(within(card).getByText(first.why)).toBeInTheDocument()
  })

  it('formats the rating count with a thousands separator', () => {
    const card = renderCard(withRestaurant(first, { rating: 4.6, rating_count: 1487 }))

    expect(within(card).getByText('4.6')).toBeInTheDocument()
    expect(within(card).getByText('(1,487)')).toBeInTheDocument()
  })

  it('shows distance only when the search sent coordinates', () => {
    expect(within(renderCard(first)).getByText(/mi away/)).toBeInTheDocument()
  })

  it('hides distance when the search had no coordinates', () => {
    expect(within(renderCard(noLocation.results[0])).queryByText(/mi away/)).not.toBeInTheDocument()
  })

  it.each([
    [true, 'Open now'],
    [false, 'Closed'],
    [null, 'Hours unknown'],
  ])('labels open_now %s as "%s"', (openNow, label) => {
    const card = renderCard(withRestaurant(first, { open_now: openNow }))
    expect(within(card).getByText(label)).toBeInTheDocument()
  })

  it('marks matched and caveat chips for screen readers', () => {
    const item: ResultItem = { ...first, matched: ['ramen'], caveats: ['vegan options unconfirmed'] }
    const card = renderCard(item)

    expect(within(card).getByText('Ramen')).toBeInTheDocument()
    expect(within(card).getByText('Matched:', { exact: false })).toHaveClass('sr-only')
    expect(within(card).getByText('Vegan options unconfirmed')).toBeInTheDocument()
    expect(within(card).getByText('Not confirmed:', { exact: false })).toHaveClass('sr-only')
  })

  it('omits the chip row when there is nothing to show', () => {
    const card = renderCard({ ...first, matched: [], caveats: [] })
    expect(within(card).queryByRole('list')).not.toBeInTheDocument()
  })

  it('opens Directions and Website in a new tab, safely', () => {
    const card = renderCard(first)

    for (const name of ['Directions', 'Website']) {
      const link = within(card).getByRole('link', { name })
      expect(link).toHaveAttribute('target', '_blank')
      expect(link).toHaveAttribute('rel', 'noopener noreferrer')
    }
  })

  it('shows the phone number as a link that dials it without punctuation', () => {
    const card = renderCard(withRestaurant(first, { phone: '(206) 568-7669' }))
    const link = within(card).getByRole('link', { name: 'Call (206) 568-7669' })
    expect(link).toHaveTextContent('(206) 568-7669')
    expect(link).toHaveAttribute('href', 'tel:2065687669')
  })

  it.each([
    [true, true],
    [false, false],
    [null, false],
  ])('with reservable %s, shows the reservations label: %s', (reservable, shown) => {
    const card = renderCard(withRestaurant(first, { reservable }))
    expect(within(card).queryByText('Takes reservations') !== null).toBe(shown)
  })

  it('hides actions whose data is missing, like the real DANBO result with no phone', () => {
    const danbo = withLocation.results.find((result) => result.restaurant.name.startsWith('Ramen DANBO'))!
    const card = renderCard(withRestaurant(danbo, { website: null }))

    expect(within(card).queryByRole('link', { name: /^Call/ })).not.toBeInTheDocument()
    expect(within(card).queryByRole('link', { name: 'Website' })).not.toBeInTheDocument()
    expect(within(card).getByRole('link', { name: 'Directions' })).toBeInTheDocument()
  })

  describe('photo', () => {
    const photo = {
      url: 'https://lh3.example/image',
      author_name: 'Jane D.',
      author_url: 'https://maps.example/jane',
      maps_url: 'https://maps.example/photo',
    }
    const photoName = `Photo of ${first.restaurant.name}`

    it('shows the photo with its author and a link to it on Google Maps', () => {
      const card = renderCard(withRestaurant(first, { photo }))

      expect(within(card).getByRole('img', { name: photoName })).toHaveAttribute('src', photo.url)
      expect(within(card).getByRole('link', { name: 'Jane D.' })).toHaveAttribute('href', photo.author_url)
      expect(within(card).getByRole('link', { name: 'View on Google Maps' })).toHaveAttribute('href', photo.maps_url)
    })

    it('removes the photo and its credit when the image fails to load', () => {
      const card = renderCard(withRestaurant(first, { photo }))
      fireEvent.error(within(card).getByRole('img', { name: photoName }))

      expect(within(card).queryByRole('img')).not.toBeInTheDocument()
      expect(within(card).queryByText('Jane D.')).not.toBeInTheDocument()
    })

    it('shows no image when the restaurant has no photo', () => {
      const card = renderCard(withRestaurant(first, { photo: null }))
      expect(within(card).queryByRole('img')).not.toBeInTheDocument()
    })
  })

  it('shows model text as plain text, never as HTML', () => {
    const card = renderCard({ ...first, why: '<img src=x onerror=alert(1)> great broth' })

    expect(within(card).getByText('<img src=x onerror=alert(1)> great broth')).toBeInTheDocument()
    expect(card.querySelector('img')).toBeNull()
  })
})
