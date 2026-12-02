import { apiBaseUrl, fetchWithRecovery } from '@/lib/api'
import type { Indicator, Observation, Region } from '../data/api'
import type { EnvironmentalInsights } from '../insights/types'

export type AssumptionKey = 'temperature_change_c' | 'rainfall_change_percent' | 'forest_cover_change_percent'
export type Assumptions = Record<AssumptionKey, string>
export type RegionalOptions = { period?: string; substitute?: string; acknowledge_substitute?: boolean }
type BaselineRow = Omit<Observation, 'value'> & { value: string }
export type BaselineChoices = {
  periods: string[]
  available: Indicator[]
  missing: Indicator[]
  baseline: Partial<Record<Indicator, BaselineRow>>
  alternatives: { id: string; indicators: Partial<Record<Indicator, { period: string; resolution: string; source_url: string; value: string; unit: string }>> }[]
}
export type ScenarioRequest = Assumptions & { region: string; scenario_name: string; target_year: number; baseline_options?: RegionalOptions }
export type Preset = { id: string; name: string; interpretation: string; assumptions: Assumptions }
export type Outcome = {
  projected_value: string
  unit: string
  absolute_change: string
  absolute_unit: string
  relative_change_percent: string | null
}
export type Simulation = {
  scenario_name: string
  target_year: number
  assumptions: Assumptions
  baseline_snapshot: {
    region: Region
    indicators: Partial<Record<Indicator, BaselineRow>>
    missing_indicators?: Indicator[] | null
    geography?: { location_id: string; kind: string; catalog_version: string } | null
    selection?: RegionalOptions | null
    provenance?: Partial<Record<Indicator, { location_id: string; quality: string; resolution: string }>> | null
  }
  results: Partial<Record<Indicator, Outcome>>
  insights: EnvironmentalInsights
  model: { version: string; interpretation: string; target_year_role: string; limitations: string[] }
}

export async function simulationRequest<T>(path: string, signal: AbortSignal, init?: RequestInit): Promise<T> {
  const method = (init?.method ?? 'GET').toUpperCase()
  const fetcher = method === 'GET' || method === 'HEAD' ? fetchWithRecovery : fetch
  const response = await fetcher(`${apiBaseUrl}/api/simulations${path}`, { ...init, signal, cache: 'no-store' })
  if (!response.ok) {
    const data = await response.json().catch(() => null)
    const detail = data?.error?.issues?.[0]?.message ?? data?.error?.message
    throw new Error(typeof detail === 'string' ? detail : `The simulation API returned HTTP ${response.status}.`)
  }
  return response.json() as Promise<T>
}

export const getPresets = (signal: AbortSignal) => simulationRequest<Preset[]>('/presets', signal)

export const runSimulation = (body: ScenarioRequest, signal: AbortSignal) =>
  simulationRequest<Simulation>('', signal, {
    method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body),
  })

export const getBaselineChoices = (location: string, period: string, signal: AbortSignal) =>
  simulationRequest<BaselineChoices>(`/baselines/${encodeURIComponent(location)}${period ? `?period=${encodeURIComponent(period)}` : ''}`, signal)
