import type { Indicator } from '../data/api'
import type { AssumptionKey, Assumptions, ScenarioRequest } from './api'

export const controls = [
  { key: 'temperature_change_c', indicator: 'temperature', label: 'Temperature change', unit: '°C', min: -2, max: 5 },
  { key: 'rainfall_change_percent', indicator: 'rainfall', label: 'Rainfall change', unit: '%', min: -50, max: 50 },
  { key: 'forest_cover_change_percent', indicator: 'forest_cover', label: 'Forest cover change', unit: '%', min: -50, max: 50 },
] as const

const defaultAssumptions: Assumptions = {
  temperature_change_c: '0', rainfall_change_percent: '0', forest_cover_change_percent: '0',
}

export const presetYears = ['2030', '2040', '2050']
export const defaultYear = presetYears.find(year => Number(year) > new Date().getFullYear()) ?? 'custom'

export type Settings = {
  name: string
  year: string
  customYear: string
  preset: string
  assumptions: Assumptions
}

export function initialSettings(): Settings {
  return { name: '', year: defaultYear, customYear: '', preset: 'custom', assumptions: { ...defaultAssumptions } }
}

export function validAdjustment(key: AssumptionKey, value: string) {
  const control = controls.find(item => item.key === key)!
  return /^-?(?:\d+(?:\.\d0*)?|\.\d0*)$/.test(value) && Number(value) >= control.min && Number(value) <= control.max
}

export function prepareScenario(region: string, settings: Settings): ScenarioRequest | string {
  const name = settings.name.trim()
  const year = settings.year === 'custom' ? settings.customYear : settings.year
  if (!region) return 'Choose a study region.'
  if (!name || name.length > 120) return 'Enter a scenario name of 1 to 120 characters.'
  if (!/^\d{4}$/.test(year) || Number(year) <= new Date().getFullYear()) return 'Enter a four-digit year after the current year.'
  for (const { key, label, min, max } of controls) {
    if (!validAdjustment(key, settings.assumptions[key])) {
      return `${label} must be between ${min} and ${max}, in steps of 0.1.`
    }
  }
  return { region, scenario_name: name, target_year: Number(year), ...settings.assumptions }
}

export function estimateBaseline(baseline: Partial<Record<Indicator, { value: number; unit: string }>>, assumptions: Assumptions) {
  const values: Partial<Record<Indicator, { value: number; unit: string }>> = {}
  for (const { key, indicator } of controls) {
    const row = baseline[indicator]
    if (!row || !Number.isFinite(row.value) || !validAdjustment(key, assumptions[key])) continue
    const change = Number(assumptions[key])
    const value = indicator === 'temperature' ? row.value + change : row.value * (1 + change / 100)
    values[indicator] = { value, unit: row.unit }
  }
  return values
}
