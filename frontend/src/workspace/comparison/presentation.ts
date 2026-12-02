import type { Indicator } from '../data/api'
import type { ComparisonId } from './api'

export const choices: { id: ComparisonId; label: string }[] = [
  { id: 'baseline', label: 'Baseline' },
  { id: 'best', label: 'Best case' },
  { id: 'moderate', label: 'Moderate case' },
  { id: 'worst', label: 'Worst case' },
  { id: 'custom', label: 'Current custom' },
]

export const indicators: { id: Indicator; label: string; short: string }[] = [
  { id: 'temperature', label: 'Average annual temperature', short: 'Temperature' },
  { id: 'rainfall', label: 'Annual rainfall', short: 'Rainfall' },
  { id: 'forest_cover', label: 'Forest cover', short: 'Forest cover' },
]

const formatter = new Intl.NumberFormat('en', { maximumFractionDigits: 4 })
const signedFormatter = new Intl.NumberFormat('en', { maximumFractionDigits: 4, signDisplay: 'exceptZero' })

export function formatValue(value: string | number, signed = false) {
  return (signed ? signedFormatter : formatter).format(Number(value))
}

export function defaultSelection(includeCustom: boolean): ComparisonId[] {
  return includeCustom ? ['baseline', 'best', 'moderate', 'custom'] : ['baseline', 'best', 'moderate', 'worst']
}
