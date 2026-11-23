import { useEffect, useRef } from 'react'

// Moves keyboard and screen-reader focus to an element (usually a screen's heading) when it appears
// and whenever `key` changes, so a new screen or a refreshed result list is announced.
// The element needs tabIndex={-1} to be focusable without joining the Tab order.
export function useFocusOnChange<T extends HTMLElement>(key: unknown) {
  const ref = useRef<T>(null)

  useEffect(() => {
    ref.current?.focus()
  }, [key])

  return ref
}
