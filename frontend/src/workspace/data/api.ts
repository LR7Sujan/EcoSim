import { apiBaseUrl } from '@/lib/api'

export type Indicator = 'temperature' | 'rainfall' | 'forest_cover'
export type Quality = 'verified' | 'derived' | 'demonstration' | 'unverified'
export type Region = { id: string; name: string; state: string; country: string }
export type Observation = {
  region: string
  indicator: Indicator
  value: number
  unit: string
  observation_period: string
  source: string
  source_url: string
  scope: string
  data_quality: Quality
  notes: string
}
export type Baseline = { region: Region; baseline: Partial<Record<Indicator, Observation>>; records: Observation[] }

async function request<T>(path: string, signal: AbortSignal, init?: RequestInit): Promise<T> {
  const response = await fetch(`${apiBaseUrl}/api${path}`, {
    cache: 'no-store',
    ...init,
    signal,
  })
  if (!response.ok) {
    const payload = await response.json().catch(() => null)
    throw new Error(typeof payload?.detail === 'string' ? payload.detail : `API returned HTTP ${response.status}.`)
  }
  return response.json() as Promise<T>
}

function regionPath(id: string) {
  return `/regions/${encodeURIComponent(id)}/baseline`
}

export const getRegions = (signal: AbortSignal) => request<Region[]>('/regions', signal)
export const getBaseline = (id: string, signal: AbortSignal) => request<Baseline>(regionPath(id), signal)
export const exportUrl = (id: string) => `${apiBaseUrl}/api${regionPath(id)}.csv`
export const importCsv = (file: File, signal: AbortSignal) => request<{ changed: number }>('/datasets/import', signal, {
  method: 'POST',
  headers: { 'Content-Type': 'text/csv; charset=utf-8' },
  body: file,
})
