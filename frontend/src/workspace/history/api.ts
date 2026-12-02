import { apiBaseUrl } from '@/lib/api'
import type { ScenarioRequest, Simulation } from '../simulator/api'

export type SavedScenario = { id: string; created_at: string; simulation: Simulation }
export type ScenarioSummary = { id: string; scenario_name: string; region: string; region_name: string; target_year: number; created_at: string }
export type ScenarioList = { items: ScenarioSummary[]; total: number }
export type ScenarioFilter = { search?: string; region?: string; year?: string; sort?: 'newest' | 'oldest'; limit?: number; offset?: number }

async function request<T>(path = '', init?: RequestInit): Promise<T> {
  const timeout = AbortSignal.timeout(10000)
  const signal = init?.signal ? AbortSignal.any([init.signal, timeout]) : timeout
  const response = await fetch(`${apiBaseUrl}/api/scenarios${path}`, { cache: 'no-store', ...init, signal })
  if (!response.ok) {
    const data = await response.json().catch(() => null)
    const detail = data?.error?.issues?.[0]?.message ?? data?.error?.message
    throw new Error(typeof detail === 'string' ? detail : `Saved scenarios API returned HTTP ${response.status}.`)
  }
  return response.status === 204 ? undefined as T : response.json() as Promise<T>
}

function json(method: string, body: unknown): RequestInit {
  return { method, headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) }
}

export function listScenarios(filter: ScenarioFilter, signal?: AbortSignal) {
  const params = new URLSearchParams()
  for (const [key, value] of Object.entries(filter)) {
    if (value !== undefined && value !== '') params.set(key, String(value))
  }
  return request<ScenarioList>(`?${params}`, { signal })
}

export const saveScenario = (id: string, settings: ScenarioRequest, result: Simulation) =>
  request<SavedScenario>('', json('POST', {
    id, request: settings, baseline_snapshot: result.baseline_snapshot, model_version: result.model.version,
  }))

export const getSavedScenario = (id: string, signal?: AbortSignal) => request<SavedScenario>(`/${encodeURIComponent(id)}`, { signal })
export const renameScenario = (id: string, name: string) =>
  request<SavedScenario>(`/${encodeURIComponent(id)}`, json('PATCH', { scenario_name: name }))
export const duplicateScenario = (id: string) => request<SavedScenario>(`/${encodeURIComponent(id)}/duplicate`, { method: 'POST' })
export const deleteScenario = (id: string) => request<void>(`/${encodeURIComponent(id)}`, { method: 'DELETE' })

export function comparisonLink(region: string, ids: string[]) {
  const params = new URLSearchParams({ region })
  ids.forEach(id => params.append('saved', id))
  return `/app/comparison?${params}`
}

const formatter = new Intl.DateTimeFormat(undefined, { dateStyle: 'medium', timeStyle: 'short' })
export const formatCreated = (value: string) => formatter.format(new Date(value))
