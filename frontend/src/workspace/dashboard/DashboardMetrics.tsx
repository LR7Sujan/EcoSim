import { AnimatedValue } from '@/components/ui/animated-value'
import { motion, useReducedMotion } from 'framer-motion'
import { MetricCard } from '@/components/ui/feedback'
import { indicatorInfo } from '../data/indicators'
import { periodLabel, qualityLabels } from '../data/observations'
import type { Baseline, Indicator } from '../data/api'

export const dashboardIndicators = Object.keys(indicatorInfo) as Indicator[]

export function DashboardMetrics({ data }: { data: Baseline }) {
  const reduced = useReducedMotion()
  return (
    <div className="analytics-metrics">
      {dashboardIndicators.map((indicator, index) => {
        const { label, icon } = indicatorInfo[indicator]
        const row = data.baseline[indicator]
        const title = indicator === 'temperature' && row?.data_quality === 'derived' ? `${label} proxy` : label
        const description = row
          ? [row.scope, periodLabel(row.observation_period), qualityLabels[row.data_quality]].filter(Boolean).join(' · ')
          : 'No baseline is available for this indicator.'
        return (
          <motion.div className={`analytics-metric analytics-${indicator}`} key={indicator}
            initial={reduced ? false : { opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }}
            transition={{ delay: reduced ? 0 : index * 0.075, duration: reduced ? 0 : 0.32 }}>
            <MetricCard title={title} icon={icon} description={description}
              value={row ? <AnimatedValue value={row.value} unit={row.unit} /> : 'Unavailable'} />
          </motion.div>
        )
      })}
    </div>
  )
}
