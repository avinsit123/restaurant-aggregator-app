import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it, vi } from 'vitest'
import type { SearchResponse } from '../api/types'
import ramenWithLocation from '../test/fixtures/ramenWithLocation.json'
import { ResultsMap } from './ResultsMap'
import { ResultsScreen } from './ResultsScreen'

const fixture = ramenWithLocation as SearchResponse

describe('ResultsMap', () => {
  it('renders numbered pins for results with coordinates and calls onSelect on click', async () => {
    const user = userEvent.setup()
    const onSelect = vi.fn()

    render(
      <ResultsMap
        results={fixture.results}
        userCoords={{ lat: 47.62, lng: -122.321 }}
        activeId={null}
        onSelect={onSelect}
      />,
    )

    expect(screen.getByRole('region', { name: 'Map of restaurant results' })).toBeInTheDocument()
    expect(screen.getByText('You are here')).toBeInTheDocument()
    const pin1 = screen.getByText('1')
    const pin2 = screen.getByText('2')
    expect(pin1).toHaveClass('rf-pin')
    expect(pin2).toHaveClass('rf-pin')

    await user.click(pin2)
    expect(onSelect).toHaveBeenCalledWith(fixture.results[1].restaurant.id)
  })

  it('highlights the active pin and omits the user pin when userCoords is null', () => {
    render(
      <ResultsMap
        results={fixture.results}
        userCoords={null}
        activeId={fixture.results[0].restaurant.id}
        onSelect={vi.fn()}
      />,
    )

    expect(screen.queryByText('You are here')).not.toBeInTheDocument()
    expect(screen.getByText('1')).toHaveClass('rf-pin-active')
    expect(screen.getByText('2')).not.toHaveClass('rf-pin-active')
  })
})

describe('ResultsScreen map integration', () => {
  it('shows the map and mobile toggle when results have coordinates', async () => {
    const user = userEvent.setup()
    render(<ResultsScreen response={fixture} refinedWith={null} userCoords={null} onRefine={vi.fn()} />)

    expect(screen.getByRole('region', { name: 'Map of restaurant results' })).toBeInTheDocument()
    const toggle = screen.getByRole('button', { name: 'Show map' })
    expect(toggle).toHaveAttribute('aria-expanded', 'false')

    await user.click(toggle)
    expect(screen.getByRole('button', { name: 'Hide map' })).toHaveAttribute('aria-expanded', 'true')
  })

  it('omits the map when no results have coordinates', () => {
    const withoutCoords: SearchResponse = {
      ...fixture,
      results: fixture.results.map((item) => ({
        ...item,
        restaurant: { ...item.restaurant, coords: null },
      })),
    }

    render(<ResultsScreen response={withoutCoords} refinedWith={null} userCoords={null} onRefine={vi.fn()} />)

    expect(screen.queryByRole('region', { name: 'Map of restaurant results' })).not.toBeInTheDocument()
    expect(screen.queryByRole('button', { name: /map/i })).not.toBeInTheDocument()
  })

  it('highlights the matching card when its map pin is clicked', async () => {
    const user = userEvent.setup()
    render(<ResultsScreen response={fixture} refinedWith={null} userCoords={null} onRefine={vi.fn()} />)

    await user.click(screen.getByText('2'))
    const cards = screen.getAllByRole('article')
    expect(cards[1]).toHaveClass('ring-2')
    expect(cards[0]).not.toHaveClass('ring-2')
  })
})
