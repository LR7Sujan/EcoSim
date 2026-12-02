import { useEffect, useState } from 'react'
import { apiBaseUrl } from '@/lib/api'

type ImportEvent = { id: number; source: string; imported_at: string; processed: number; changed: number }
export type Overview = {
  indexed: Record<string, number>; covered: Record<string, number>; geography_version: string
  observations: number; assumptions: number; unavailable: number
  latest_retrieval: string | null; latest_publication: string | null
  last_import: ImportEvent | null; versions: ImportEvent[]
}
export type CoverageRow = {
  id: string; name: string; kind: string; official_code: string
  available: string[]; missing: string[]; observations: number
}
export type CoveragePage = { items: CoverageRow[]; total: number }
type Provenance = {
  indicator: string; statistic: string; series: string; source_url: string
  spatial_resolution: string; quality: string
}
export type CoverageSource = Provenance & { periods: string[] }
export type Plot = Provenance & { unit: string; period?: string; points: { period: string; value: number }[] }
export type RegionData = {
  location: { id: string; name: string; kind: string }; history_region_ids: string[]
  metrics: Record<string, { value: number; unit: string; scope: string; observation_period: string; source_url: string }>
  context: (Provenance & { value: number; unit: string; period: string })[]
  historical: Plot[]; seasonal: Plot[]
}

export const labels: Record<string, string> = {
  temperature: 'Average temperature', annual_rainfall: 'Annual rainfall', monthly_rainfall: 'Monthly rainfall',
  forest_cover: 'Forest cover', forest_area: 'Forest area', minimum_temperature: 'Minimum temperature',
  maximum_temperature: 'Maximum temperature', aqi: 'AQI', pm25: 'PM2.5', pm10: 'PM10',
  population_density: 'Population density', urban_land_area: 'Urban land area',
  agricultural_land_area: 'Agricultural land area', relative_humidity: 'Relative humidity',
}
export const kindLabels: Record<string, string> = {
  country: 'India', state: 'State', union_territory: 'Union territory', district: 'Current district',
  historic_district: 'Census 2011 district', town: 'Census town', urban_body: 'Urban local body',
}
export const number = new Intl.NumberFormat('en-IN', { maximumFractionDigits: 2 })
export const analyticsUrl = (path: string) => `${apiBaseUrl}/api/analytics/${path}`

export function useAnalytics<T>(path: string) {
  const [result, setResult] = useState<{ path: string; data?: T }>()
  const [attempt, setAttempt] = useState(0)

  useEffect(() => {
    if (!path) return
    const controller = new AbortController()
    fetch(analyticsUrl(path), { signal: AbortSignal.any([controller.signal, AbortSignal.timeout(10000)]) })
      .then(response => {
        if (!response.ok) throw new Error('Analytics unavailable')
        return response.json() as Promise<T>
      })
      .then(data => { if (!controller.signal.aborted) setResult({ path, data }) })
      .catch(() => { if (!controller.signal.aborted) setResult({ path }) })
    return () => controller.abort()
  }, [path, attempt])

  const active = result?.path === path ? result : undefined
  return { data: active?.data, error: !!active && !active.data,
    retry: () => { setResult(undefined); setAttempt(previous => previous + 1) } }
}
