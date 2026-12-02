import type { Baseline, Indicator, Quality } from './api'

export const qualityLabels: Record<Quality, string> = {
  verified: 'Verified source',
  derived: 'Derived from source',
  demonstration: 'Demonstration',
  unverified: 'Imported · unverified',
}

export function periodLabel(period: string) {
  return period.replace('/', '–').replace('-', '–')
}

export function historicalObservations(data: Baseline, indicator: Indicator) {
  const baseline = data.baseline[indicator]
  if (!baseline?.scope) return []
  const observations = data.records.filter(row => row.indicator === indicator
    && row.scope === baseline.scope && row.unit === baseline.unit
    && row.data_quality === 'verified' && /^\d{4}$/.test(row.observation_period))
    .sort((a, b) => a.observation_period.localeCompare(b.observation_period))

  return new Set(observations.map(row => row.observation_period)).size > 1 ? observations : []
}
