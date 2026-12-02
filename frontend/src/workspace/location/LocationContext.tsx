import { createContext, useContext, useEffect, useState, type ReactNode } from 'react'
import { useLocation, useNavigate } from 'react-router-dom'
import { apiBaseUrl } from '@/lib/api'

export type PlaceLabel = { id: string; name: string; kind: string }
export type Place = PlaceLabel & { parents: PlaceLabel[] }
export type PlacePage = { items: Place[]; total: number }
type Availability = { region_id: string; baseline_registered: boolean; simulation_ready: boolean; observation_count: number; missing: string[] }

export const india: Place = { id: 'india', name: 'India', kind: 'country', parents: [] }

export async function geography<T>(path: string, signal: AbortSignal): Promise<T> {
  const response = await fetch(`${apiBaseUrl}/api/geography/${path}`, {
    signal: AbortSignal.any([signal, AbortSignal.timeout(10000)]),
  })
  if (!response.ok) throw new Error('Location data could not be loaded.')
  return response.json()
}

function read<T>(key: string, fallback: T): T {
  try { return JSON.parse(localStorage.getItem(key) ?? 'null') ?? fallback } catch { return fallback }
}

function write(key: string, value: unknown) {
  try { localStorage.setItem(key, JSON.stringify(value)) } catch { /* Preferences remain available in memory. */ }
}

function usePreference<T>(key: string, fallback: T) {
  const [value, setValue] = useState(() => read(key, fallback))
  useEffect(() => write(key, value), [key, value])
  return [value, setValue] as const
}

type Selection = {
  place: Place | null
  availability?: Availability
  failed: boolean
  recent: Place[]
  favorites: Place[]
  select: (place: Place | null) => void
  favorite: (place: Place) => void
  retry: () => void
}
const Context = createContext<Selection | null>(null)

export function LocationProvider({ children }: { children: ReactNode }) {
  const [place, setPlace] = usePreference<Place | null>('ecosim-location-v1', null)
  const [recent, setRecent] = usePreference<Place[]>('ecosim-location-recent-v1', [])
  const [favorites, setFavorites] = usePreference<Place[]>('ecosim-location-favorites-v1', [])
  const [result, setResult] = useState<{ id: string; data?: Availability }>()
  const [attempt, setAttempt] = useState(0)
  const navigate = useNavigate()
  const route = useLocation()
  const id = place?.id

  useEffect(() => {
    if (!id) return
    const controller = new AbortController()
    geography<Availability>(`locations/${encodeURIComponent(id)}/availability`, controller.signal)
      .then(data => { if (!controller.signal.aborted) setResult({ id, data }) })
      .catch(() => { if (!controller.signal.aborted) setResult({ id }) })
    return () => controller.abort()
  }, [id, attempt])

  function select(next: Place | null) {
    if (next?.id === id) return
    setResult(undefined)
    setPlace(next)
    if (next) setRecent(previous => [next, ...previous.filter(item => item.id !== next.id)].slice(0, 6))
    if (route.search && ['/app/comparison', '/app/reports'].includes(route.pathname)) {
      navigate(route.pathname, { replace: true })
    }
  }

  const active = result?.id === id ? result : undefined
  return (
    <Context.Provider value={{
      place, recent, favorites, select, availability: active?.data, failed: !!active && !active.data,
      favorite: next => setFavorites(previous => previous.some(item => item.id === next.id)
        ? previous.filter(item => item.id !== next.id) : [next, ...previous].slice(0, 12)),
      retry: () => { setResult(undefined); setAttempt(previous => previous + 1) },
    }}>{children}</Context.Provider>
  )
}

export function useStudyLocation() {
  const context = useContext(Context)
  if (!context) throw new Error('LocationProvider is missing')
  return context
}
