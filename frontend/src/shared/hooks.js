import { useCallback, useEffect, useState, useSyncExternalStore } from 'react'

export function useMediaQuery(query) {
  const subscribe = useCallback(
    (onChange) => {
      const list = window.matchMedia?.(query)
      list?.addEventListener('change', onChange)
      return () => list?.removeEventListener('change', onChange)
    },
    [query],
  )
  return useSyncExternalStore(subscribe, () => window.matchMedia?.(query).matches ?? false)
}

export function useStoredState(key, fallback, allowed) {
  const [value, setValue] = useState(() => {
    const saved = localStorage.getItem(key)
    return allowed.includes(saved) ? saved : fallback
  })
  useEffect(() => localStorage.setItem(key, value), [key, value])
  return [value, setValue]
}
