import { useState } from 'react'
import { Bar, BarChart, CartesianGrid, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { useReducedMotion } from 'framer-motion'
import { ChartContainer } from '@/components/ui/feedback'
import { labels, number, type Plot } from './api'

export default function PlotPanel({ title, plots, bars = false }: { title: string; plots: Plot[]; bars?: boolean }) {
  const [index, setIndex] = useState(0)
  const reduced = useReducedMotion()
  const plot = plots[index] ?? plots[0]
  const label = (period: string) => bars
    ? new Intl.DateTimeFormat('en', { month: 'short', timeZone: 'UTC' }).format(new Date(Date.UTC(2000, +period.slice(-2) - 1)))
    : period
  const axis = bars
    ? <XAxis dataKey="period" tickFormatter={label} minTickGap={12} tick={{ fontSize: 11, fill: 'var(--ws-muted)' }} />
    : <XAxis dataKey="year" type="number" domain={['dataMin', 'dataMax']} allowDecimals={false}
        minTickGap={12} tick={{ fontSize: 11, fill: 'var(--ws-muted)' }} />
  const yAxis = <YAxis width={45} unit={plot?.unit === '%' ? '%' : ''} tick={{ fontSize: 11, fill: 'var(--ws-muted)' }} />
  const grid = <CartesianGrid vertical={false} stroke="var(--ws-border)" />
  const tooltip = <Tooltip labelFormatter={value => label(String(value))}
    formatter={value => [`${number.format(Number(value))} ${plot.unit}`, labels[plot.indicator]]} />
  const color = bars || plot?.indicator === 'annual_rainfall' ? '#418ac3' : plot?.indicator === 'temperature' ? '#c87540' : '#33a078'
  return <ChartContainer title={title} description={bars ? "Monthly totals from one source and period" : "Annual observations from a single comparable series"}>
    {plot ? <>
      {plots.length > 1 && <label className="ws-field">Series
        <select value={Math.min(index, plots.length - 1)} onChange={event => setIndex(Number(event.target.value))}>
          {plots.map((item, i) => <option key={i} value={i}>{labels[item.indicator]} · {item.period ?? item.statistic} · {item.series}</option>)}
        </select>
      </label>}
      <p className="ws-muted">{labels[plot.indicator]} ({plot.unit}) · {plot.spatial_resolution} {plot.period && `· ${plot.period}`}</p>
      <div className="nation-chart">
        <ResponsiveContainer width="100%" height="100%">
          {bars
            ? <BarChart data={plot.points}>{grid}{axis}{yAxis}{tooltip}<Bar dataKey="value" fill={color} radius={[4, 4, 0, 0]} isAnimationActive={!reduced} animationDuration={300} /></BarChart>
            : <LineChart data={plot.points.map(point => ({ ...point, year: Number(point.period) }))}>{grid}{axis}{yAxis}{tooltip}<Line dataKey="value" stroke={color} strokeWidth={2} dot={plot.points.length < 12}
              isAnimationActive={!reduced} animationDuration={300} /></LineChart>}
        </ResponsiveContainer>
      </div>
      <details className="analytics-values"><summary>View exact chart values</summary>
        <dl>{plot.points.map(point => <div key={point.period}><dt>{label(point.period)}</dt><dd>{number.format(point.value)} {plot.unit}</dd></div>)}</dl>
      </details>
      <a href={plot.source_url} target="_blank" rel="noreferrer">Series source</a>
    </> : <p className="ws-muted">{bars ? 'A complete 12-month rainfall series is unavailable for this location.' : 'Comparable historical observations are unavailable for this location.'}</p>}
  </ChartContainer>
}

