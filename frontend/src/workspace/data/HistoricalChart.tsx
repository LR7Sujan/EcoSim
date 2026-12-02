import { useReducedMotion } from 'framer-motion'
import { CartesianGrid, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { EmptyState } from '@/components/ui/feedback'
import { indicatorInfo } from './indicators'
import { historicalObservations } from './observations'
import type { Baseline, Indicator, Observation } from './api'

export function ObservationPlot({ indicator, points, accent = 'var(--ws-accent)' }: {
  indicator: Indicator
  points: Observation[]
  accent?: string
}) {
  const reducedMotion = useReducedMotion()
  const series = points.map(row => ({ year: Number(row.observation_period), value: row.value }))
  const unit = points[0].unit

  return (
    <div className="data-plot">
      <ResponsiveContainer width="100%" height="100%" minWidth={0}>
        <LineChart data={series} margin={{ top: 13, right: 20, bottom: 0, left: 0 }}>
          <CartesianGrid stroke="var(--ws-border)" vertical={false} />
          <XAxis type="number" dataKey="year" domain={['dataMin', 'dataMax']} allowDecimals={false}
            padding={{ left: 8, right: 8 }} ticks={series.map(point => point.year)} tick={{ fill: 'var(--ws-muted)', fontSize: 12 }} stroke="var(--ws-border)" />
          <YAxis width={55} unit={unit} domain={indicator === 'forest_cover' ? [0, 100] : ['auto', 'auto']}
            tick={{ fill: 'var(--ws-muted)', fontSize: 12 }} stroke="var(--ws-border)" />
          <Tooltip contentStyle={{ background: 'var(--ws-surface)', borderColor: 'var(--ws-border)' }}
            labelStyle={{ color: 'var(--ws-text)' }} itemStyle={{ color: accent }} />
          <Line type="linear" dataKey="value" unit={unit} name={indicatorInfo[indicator].label}
            stroke={accent} strokeWidth={2.5} dot={{ r: 4 }} isAnimationActive={!reducedMotion} animationDuration={320} />
        </LineChart>
      </ResponsiveContainer>
    </div>
  )
}

export function HistoricalChart({ data }: { data: Baseline }) {
  const series = (Object.keys(indicatorInfo) as Indicator[]).flatMap(indicator => {
    const points = historicalObservations(data, indicator)
    return points.length ? [{ indicator, scope: points[0].scope, points }] : []
  })

  if (!series.length) {
    return <EmptyState title="No comparable historical series" description="A chart needs at least two verified observations with distinct years for the same coverage." />
  }

  return series.map(({ indicator, scope, points }) => (
    <section className="data-chart" key={indicator} aria-label={`${indicatorInfo[indicator].label} history`}>
      <h3>{indicatorInfo[indicator].label} · {scope}</h3>
      <p className="ws-muted">Published assessment years and values. Exact values are in the dataset table.</p>
      <ObservationPlot indicator={indicator} points={points} />
    </section>
  ))
}
