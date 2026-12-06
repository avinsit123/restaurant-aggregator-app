import L from 'leaflet'
import 'leaflet/dist/leaflet.css'
import { useEffect, useRef } from 'react'
import type { Coords, ResultItem } from '../api/types'
import { formatRating } from '../lib/format'

const TILE_URL = 'https://tile.openstreetmap.org/{z}/{x}/{y}.png'
const TILE_ATTRIBUTION = '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'

type ResultsMapProps = {
  results: ResultItem[]
  userCoords: Coords | null
  activeId: string | null
  onSelect: (id: string) => void
  visible?: boolean
}

export function ResultsMap({ results, userCoords, activeId, onSelect, visible = true }: ResultsMapProps) {
  const containerRef = useRef<HTMLDivElement>(null)
  const mapRef = useRef<L.Map | null>(null)
  const layerGroupRef = useRef<L.LayerGroup | null>(null)
  const markersRef = useRef<Map<string, { marker: L.Marker; rank: number }>>(new Map())
  const boundsRef = useRef<L.LatLngBounds | null>(null)
  const onSelectRef = useRef(onSelect)
  useEffect(() => {
    onSelectRef.current = onSelect
  }, [onSelect])

  // Create the Leaflet map once on mount
  useEffect(() => {
    const container = containerRef.current
    if (!container) return

    const map = L.map(container, { scrollWheelZoom: false })
    L.tileLayer(TILE_URL, { attribution: TILE_ATTRIBUTION, maxZoom: 19 }).addTo(map)
    const layerGroup = L.layerGroup().addTo(map)
    const markers = markersRef.current

    mapRef.current = map
    layerGroupRef.current = layerGroup

    let observer: ResizeObserver | undefined
    if (typeof ResizeObserver !== 'undefined') {
      observer = new ResizeObserver(() => map.invalidateSize())
      observer.observe(container)
    }

    return () => {
      observer?.disconnect()
      map.remove()
      mapRef.current = null
      layerGroupRef.current = null
      markers.clear()
    }
  }, [])

  // Sync markers and fit bounds whenever results or userCoords change
  useEffect(() => {
    const map = mapRef.current
    const layerGroup = layerGroupRef.current
    if (!map || !layerGroup) return

    layerGroup.clearLayers()
    markersRef.current.clear()

    const points: L.LatLngExpression[] = []

    results.forEach((item, index) => {
      const { coords, id } = item.restaurant
      if (!coords) return

      const rank = index + 1
      const pos: L.LatLngExpression = [coords.lat, coords.lng]
      points.push(pos)

      const marker = L.marker(pos, { icon: makePinIcon(rank, false) })
        .bindPopup(buildPopupNode(item, rank))
        .on('click', () => onSelectRef.current(id))
        .addTo(layerGroup)

      markersRef.current.set(id, { marker, rank })
    })

    if (userCoords) {
      const userPos: L.LatLngExpression = [userCoords.lat, userCoords.lng]
      points.push(userPos)
      L.marker(userPos, { icon: makeUserPinIcon(), interactive: false, zIndexOffset: 500 }).addTo(layerGroup)
    }

    if (points.length > 0) {
      const bounds = L.latLngBounds(points)
      boundsRef.current = bounds
      map.fitBounds(bounds, { padding: [36, 36], maxZoom: 16 })
    }
  }, [results, userCoords])

  // Emphasize the active pin without rebuilding the layer
  useEffect(() => {
    for (const [id, { marker, rank }] of markersRef.current) {
      const isActive = id === activeId
      marker.setIcon(makePinIcon(rank, isActive))
      marker.setZIndexOffset(isActive ? 1000 : 0)
    }
  }, [activeId])

  // Recalculate map size when revealed on mobile
  useEffect(() => {
    const map = mapRef.current
    if (!visible || !map) return
    map.invalidateSize()
    if (boundsRef.current) {
      map.fitBounds(boundsRef.current, { padding: [36, 36], maxZoom: 16 })
    }
  }, [visible])

  return (
    <div
      ref={containerRef}
      role="region"
      aria-label="Map of restaurant results"
      className="h-full w-full overflow-hidden rounded-2xl border border-stone-200/70 bg-stone-100 shadow-[0_1px_2px_rgba(68,40,20,0.05),0_8px_24px_-16px_rgba(68,40,20,0.18)]"
    />
  )
}

function makeUserPinIcon(): L.DivIcon {
  return L.divIcon({
    className: 'rf-pin-wrapper',
    html: '<span class="rf-user-pin"><span class="rf-user-dot"></span>You are here</span>',
    iconSize: [0, 0],
    iconAnchor: [0, 0],
  })
}

function makePinIcon(rank: number, active: boolean): L.DivIcon {
  return L.divIcon({
    className: 'rf-pin-wrapper',
    html: `<span class="rf-pin${active ? ' rf-pin-active' : ''}">${rank}</span>`,
    iconSize: [30, 30],
    iconAnchor: [15, 15],
    popupAnchor: [0, -16],
  })
}

// Build popup DOM nodes directly so restaurant strings are never parsed as HTML
function buildPopupNode(item: ResultItem, rank: number): HTMLElement {
  const { restaurant } = item
  const wrap = document.createElement('div')
  wrap.className = 'flex flex-col gap-1 text-sm text-zinc-900'

  const title = document.createElement('strong')
  title.textContent = `#${rank} ${restaurant.name}`
  wrap.appendChild(title)

  if (restaurant.rating != null) {
    const meta = document.createElement('span')
    meta.className = 'text-xs text-stone-600'
    meta.textContent = `★ ${formatRating(restaurant.rating)}${restaurant.primary_type ? ` · ${restaurant.primary_type}` : ''}`
    wrap.appendChild(meta)
  }

  if (restaurant.maps_url) {
    const link = document.createElement('a')
    link.href = restaurant.maps_url
    link.target = '_blank'
    link.rel = 'noopener noreferrer'
    link.className = 'text-xs font-semibold text-brand underline'
    link.textContent = 'Directions'
    wrap.appendChild(link)
  }

  return wrap
}
