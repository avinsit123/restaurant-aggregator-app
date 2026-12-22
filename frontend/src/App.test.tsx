import { act, render, screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { http, HttpResponse } from 'msw'
import { afterEach, describe, expect, it, vi } from 'vitest'
import type { SearchResponse } from './api/types'
import App from './App'
import needsLocationFixture from './test/fixtures/needsLocation.json'
import ramenNoLocationFixture from './test/fixtures/ramenNoLocation.json'
import ramenWithLocationFixture from './test/fixtures/ramenWithLocation.json'
import { server } from './test/server'

// Real responses from the live API, recorded before it returned suggested_refinements
const ramen = { ...ramenNoLocationFixture, suggested_refinements: ['Cheaper', 'With vegan broth'] } as SearchResponse
const ramenNearby = { ...ramenWithLocationFixture, suggested_refinements: [] } as SearchResponse
const needsLocation = { ...needsLocationFixture, suggested_refinements: [] } as SearchResponse

type Sent = { url: string; body: Record<string, unknown> }

// Answers POST /searches and refinements with the given responses in order, recording what was sent
function fakeApi(...answers: Array<SearchResponse | number>) {
  const sent: Sent[] = []
  const reply = async ({ request }: { request: Request }) => {
    sent.push({ url: new URL(request.url).pathname, body: (await request.json()) as Record<string, unknown> })
    const answer = answers.shift()
    if (answer === undefined) {
      throw new Error('fakeApi ran out of answers')
    }
    return typeof answer === 'number'
      ? HttpResponse.json({ detail: 'from server' }, { status: answer })
      : HttpResponse.json(answer)
  }
  server.use(http.post('/searches', reply), http.post('/searches/:id/refinements', reply))
  return sent
}

function allowLocation(lat: number, lng: number) {
  vi.stubGlobal('navigator', {
    ...navigator,
    geolocation: {
      getCurrentPosition: (success: PositionCallback) => success({ coords: { latitude: lat, longitude: lng } } as GeolocationPosition),
    },
  })
}

afterEach(() => {
  vi.unstubAllGlobals()
  window.sessionStorage.clear()
  window.history.replaceState(null, '', '/')
})

async function search(query: string) {
  const user = userEvent.setup()
  render(<App />)
  await user.type(screen.getByRole('textbox', { name: 'What are you looking for?' }), query)
  await user.click(screen.getByRole('button', { name: 'Search' }))
  return user
}

describe('App', () => {
  it('searches and shows ranked results', async () => {
    const sent = fakeApi(ramen)
    await search('ramen in Capitol Hill')

    expect(await screen.findByRole('heading', { level: 1, name: ramen.interpreted_query })).toBeInTheDocument()
    expect(screen.getAllByRole('article')).toHaveLength(ramen.results.length)
    // jsdom has no geolocation, so the search goes out without coordinates
    expect(sent).toEqual([{ url: '/searches', body: { query: 'ramen in Capitol Hill' } }])
  })

  it('sends rounded coordinates when the browser allows location', async () => {
    allowLocation(47.62049, -122.32118)
    const sent = fakeApi(ramenNearby)
    await search('ramen near me')

    await screen.findAllByRole('article')
    expect(sent[0].body).toEqual({ query: 'ramen near me', coords: { lat: 47.62, lng: -122.321 } })
    expect(screen.getAllByText(/mi away/).length).toBeGreaterThan(0)
  })

  it('sends a suggested refinement as written and says what changed', async () => {
    const sent = fakeApi(ramen, ramen)
    const user = await search('ramen in Capitol Hill')
    await screen.findAllByRole('article')

    await user.click(screen.getByRole('button', { name: 'With vegan broth' }))

    expect(await screen.findByText('Updated for “With vegan broth”.')).toBeInTheDocument()
    expect(sent[1]).toEqual({ url: `/searches/${ramen.search_id}/refinements`, body: { message: 'With vegan broth' } })
  })

  it('still lets the user type a refinement when a response has no suggestions', async () => {
    fakeApi(ramenNoLocationFixture as unknown as SearchResponse)
    await search('ramen in Capitol Hill')
    await screen.findAllByRole('article')

    expect(screen.getByRole('textbox', { name: 'Refinement' })).toBeInTheDocument()
    expect(screen.queryByRole('button', { name: 'Cheaper' })).not.toBeInTheDocument()
  })

  it('asks where to look, then searches the typed place on the same search', async () => {
    const sent = fakeApi(needsLocation, ramen)
    const user = await search('cheap tacos near me')

    expect(await screen.findByRole('heading', { name: 'Where should I look?' })).toBeInTheDocument()
    await user.type(screen.getByRole('textbox', { name: 'Neighborhood or city' }), 'Fremont, Seattle')
    await user.click(screen.getByRole('button', { name: 'Search here' }))

    await screen.findAllByRole('article')
    expect(sent[1]).toEqual({ url: `/searches/${needsLocation.search_id}/refinements`, body: { message: 'in Fremont, Seattle' } })
  })

  it('explains when "Use my location" gets nothing from the browser', async () => {
    fakeApi(needsLocation)
    const user = await search('cheap tacos near me')

    await user.click(await screen.findByRole('button', { name: 'Use my location' }))

    expect(await screen.findByRole('alert')).toHaveTextContent("Your browser didn't share a location")
  })

  it('offers Try again after a server error, and it resends the search', async () => {
    const sent = fakeApi(500, ramen)
    const user = await search('ramen in Capitol Hill')

    const alert = await screen.findByRole('alert')
    expect(alert).toHaveTextContent('Something went wrong. Please try again.')
    await user.click(screen.getByRole('button', { name: 'Try again' }))

    await screen.findAllByRole('article')
    expect(sent.map((request) => request.body)).toEqual([{ query: 'ramen in Capitol Hill' }, { query: 'ramen in Capitol Hill' }])
  })

  it('treats a 404 on refine as an expired search with no retry', async () => {
    fakeApi(ramen, 404)
    const user = await search('ramen in Capitol Hill')
    await screen.findAllByRole('article')

    await user.click(screen.getByRole('button', { name: 'Cheaper' }))

    expect(await screen.findByRole('alert')).toHaveTextContent('This search has expired. Start a new search.')
    expect(screen.queryByRole('button', { name: 'Try again' })).not.toBeInTheDocument()
  })

  it('goes back to an empty home screen on New search', async () => {
    fakeApi(ramen)
    const user = await search('ramen in Capitol Hill')
    await screen.findAllByRole('article')

    await user.click(within(screen.getByRole('banner')).getByRole('button', { name: 'New search' }))

    expect(screen.getByRole('textbox', { name: 'What are you looking for?' })).toHaveValue('')
  })

  it('restores previous results on browser Back after New search without re-calling the API', async () => {
    const sent = fakeApi(ramen)
    const user = await search('ramen in Capitol Hill')
    await screen.findAllByRole('article')
    const searchHash = window.location.hash
    expect(searchHash).toMatch(/^#s=/)

    await user.click(within(screen.getByRole('banner')).getByRole('button', { name: 'New search' }))
    expect(window.location.hash).toBe('')

    act(() => {
      window.history.replaceState(null, '', searchHash)
      window.dispatchEvent(new PopStateEvent('popstate'))
    })

    expect(await screen.findByRole('heading', { level: 1, name: ramen.interpreted_query })).toBeInTheDocument()
    expect(sent).toHaveLength(1)
  })

  it('restores pre-refinement results on browser Back', async () => {
    const refined: SearchResponse = { ...ramen, interpreted_query: 'Cheaper ramen in Capitol Hill' }
    const sent = fakeApi(ramen, refined)
    const user = await search('ramen in Capitol Hill')
    await screen.findAllByRole('article')
    const initialHash = window.location.hash

    await user.click(screen.getByRole('button', { name: 'Cheaper' }))
    expect(await screen.findByRole('heading', { level: 1, name: refined.interpreted_query })).toBeInTheDocument()
    expect(window.location.hash).not.toBe(initialHash)

    act(() => {
      window.history.replaceState(null, '', initialHash)
      window.dispatchEvent(new PopStateEvent('popstate'))
    })

    expect(await screen.findByRole('heading', { level: 1, name: ramen.interpreted_query })).toBeInTheDocument()
    expect(sent).toHaveLength(2)
  })

  it('lists recent searches on HomeScreen and never stores user GPS coordinates', async () => {
    allowLocation(47.62049, -122.32118)
    const sent = fakeApi(ramenNearby)
    const user = await search('ramen near me')
    await screen.findAllByRole('article')

    const rawStorage = window.sessionStorage.getItem('restaurant_finder_search_history') ?? ''
    expect(rawStorage).not.toContain('47.62049')
    expect(rawStorage).not.toContain('-122.32118')
    expect(rawStorage).not.toContain('userLocation')

    await user.click(within(screen.getByRole('banner')).getByRole('button', { name: 'New search' }))
    const recentSection = screen.getByRole('region', { name: 'Recent searches' })
    await user.click(within(recentSection).getByRole('button', { name: ramenNearby.interpreted_query }))

    expect(await screen.findByRole('heading', { level: 1, name: ramenNearby.interpreted_query })).toBeInTheDocument()
    expect(sent).toHaveLength(1)
  })

  it('restores a saved search when loading directly with a hash URL', async () => {
    fakeApi(ramen)
    const user = await search('ramen in Capitol Hill')
    await screen.findAllByRole('article')
    const savedHash = window.location.hash

    await user.click(within(screen.getByRole('banner')).getByRole('button', { name: 'New search' }))
    window.history.replaceState(null, '', savedHash)

    render(<App />)
    expect(screen.getAllByRole('heading', { level: 1, name: ramen.interpreted_query }).length).toBeGreaterThan(0)
  })
})
