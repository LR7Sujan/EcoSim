import type { EnvironmentalInsights } from '../insights/types'
import { simulationRequest, type Assumptions, type ScenarioRequest, type Simulation } from '../simulator/api'

export type ComparisonId = 'baseline' | 'best' | 'moderate' | 'worst' | 'custom'

export type ComparisonColumn = {
  id: string
  kind: 'baseline' | 'preset' | 'custom' | 'saved'
  name: string
  target_year: number | null
  assumptions: Assumptions | null
  results: Simulation['results']
  insights: EnvironmentalInsights
}

export type ComparisonRequest = { region: string; scenarios: ComparisonId[]; custom: ScenarioRequest | null; saved_ids: string[] }

export type ComparisonData = {
  baseline_snapshot: Simulation['baseline_snapshot']
  columns: ComparisonColumn[]
  issues: { scenario: ComparisonId; message: string }[]
  model: Simulation['model']
}

export const getComparison = (body: ComparisonRequest, signal: AbortSignal) =>
  simulationRequest<ComparisonData>('/comparison', signal, {
    method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body),
  })

export type GeographicMode = 'state' | 'district' | 'city'
export type GeographicData = {
  mode: GeographicMode
  regions: { id: string; name: string; kind: string; context: string }[]
  catalog_version: string
  indicators: {
    indicator: 'temperature' | 'rainfall' | 'forest_cover'
    comparable: boolean
    warning: string | null
    values: {
      region_id: string; value: string | null; unit: string | null; period: string | null
      source: string | null; source_url: string | null; coverage: string | null; methodology: string | null
      difference: { absolute_change: string; absolute_unit: string; relative_change_percent: string | null } | null
    }[]
    trend: { period: string; unit: string; source: string; values: Record<string, string> }[]
  }[]
}

export function getGeographicComparison(body: { mode: GeographicMode; regions: string[]; period?: string }, signal: AbortSignal) {
  return simulationRequest<GeographicData>('/geographic-comparison', signal, {
    method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body),
  })
}
