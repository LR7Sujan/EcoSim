import type { Indicator } from '../data/api'

export type EnvironmentalInsights = {
  rule_version: string
  educational_note: string
  indicators: {
    indicator: Indicator
    direction: 'increasing' | 'decreasing' | 'unchanged'
    rule_id: string
    status: string
    summary: string
    explanation: string
  }[]
  recommendations: {
    id: string
    title: string
    action: string
    triggered_by: string[]
  }[]
}
