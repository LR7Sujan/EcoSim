import { motion, useReducedMotion } from 'framer-motion'
import { ChartContainer } from '@/components/ui/feedback'
import { ObservationPlot } from '../data/HistoricalChart'
import { historicalObservations, periodLabel, qualityLabels } from '../data/observations'
import { indicatorInfo } from '../data/indicators'
import type { Baseline, Indicator } from '../data/api'

const titles: Record<Indicator, string> = {
  temperature: 'Temperature history',
  rainfall: 'Rainfall history',
  forest_cover: 'Forest cover',
}

function DashboardChart({ data, indicator }: { data: Baseline; indicator: Indicator }) {
  const reduced = useReducedMotion()
  const points = historicalObservations(data, indicator)
  const baseline = data.baseline[indicator]
  const Icon = indicatorInfo[indicator].icon
  const forest = indicator === 'forest_cover'
  const description = points.length ? `${points[0].scope} · Verified observations`
    : forest && baseline ? 'Share of the covered area' : 'Verified annual observations'

  return (
    <div className={`analytics-chart analytics-${indicator}`}>
      <ChartContainer title={titles[indicator]} description={description}>
        {points.length ? (
          <motion.div initial={reduced ? false : { opacity: 0 }} animate={{ opacity: 1 }} transition={{ duration: reduced ? 0 : 0.4 }}>
            <ObservationPlot indicator={indicator} points={points} accent="var(--indicator-ink)" />
            <details className="analytics-values">
              <summary>View exact chart values</summary>
              <dl>
                {points.map(point => (
                  <div key={point.observation_period}><dt>{point.observation_period}</dt><dd>{point.value} {point.unit}</dd></div>
                ))}
              </dl>
            </details>
          </motion.div>
        ) : forest && baseline ? (
          <div className="analytics-forest-baseline">
            <label htmlFor="forest-share">Forest cover · {baseline.value} {baseline.unit}</label>
            <meter id="forest-share" min={0} max={100} value={baseline.value} />
            <p className="ws-muted">{[baseline.scope, periodLabel(baseline.observation_period), qualityLabels[baseline.data_quality]].filter(Boolean).join(' · ')}</p>
          </div>
        ) : (
          <div className="analytics-no-series">
            <span className="ws-icon"><Icon aria-hidden="true" size={19} /></span>
            <p className="ws-muted">No verified historical series available.</p>
          </div>
        )}
      </ChartContainer>
    </div>
  )
}

export function DashboardCharts({ data }: { data: Baseline }) {
  return (
    <div className="analytics-chart-grid">
      <DashboardChart data={data} indicator="forest_cover" />
      <div className="analytics-climate">
        <DashboardChart data={data} indicator="temperature" />
        <DashboardChart data={data} indicator="rainfall" />
      </div>
    </div>
  )
}
