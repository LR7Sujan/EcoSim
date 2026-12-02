import { lazy, Suspense } from 'react'
import { ChartContainer, LoadingSkeleton, MetricCard } from '@/components/ui/feedback'
import { AnimatedValue } from '@/components/ui/animated-value'
import { indicatorInfo } from '../data/indicators'
import { labels, number, type Plot, type RegionData } from './api'

const RegionalPlot = lazy(() => import('./RegionalPlot'))

function PlotPanel({ title, plots, bars = false }: { title: string; plots: Plot[]; bars?: boolean }) {
  if (!plots.length) return <ChartContainer title={title} description={bars ? 'Monthly totals from one source and period' : 'Annual observations from a single comparable series'}>
    <p className="ws-muted">{bars ? 'A complete 12-month rainfall series is unavailable for this location.' : 'Comparable historical observations are unavailable for this location.'}</p>
  </ChartContainer>
  return <Suspense fallback={<div className="ws-card"><LoadingSkeleton label={`Loading ${title.toLowerCase()}`} /></div>}>
    <RegionalPlot title={title} plots={plots} bars={bars} />
  </Suspense>
}

export function RegionalAnalytics({ data, legacy }: { data: RegionData; legacy: boolean }) {
  const metrics = [
    { key: 'temperature', info: indicatorInfo.temperature, tone: 'temperature' },
    { key: 'annual_rainfall', info: indicatorInfo.rainfall, tone: 'rainfall' },
    { key: 'forest_cover', info: indicatorInfo.forest_cover, tone: 'forest_cover' },
  ]
  return <div className="nation-block">
    {!legacy && <div className="analytics-metrics">{metrics.map(({ key, info, tone }) => {
      const row = data.metrics[key]
      return <div key={key} className={`analytics-metric analytics-${tone}`}>
        <MetricCard title={info.label} icon={info.icon} description={row ? `${row.scope} · ${row.observation_period}` : 'No region-wide value available.'}
          value={row ? <AnimatedValue value={row.value} unit={row.unit} /> : 'Unavailable'} />
        {row && key === 'forest_cover' && <meter className="nation-forest-meter" min={0} max={100} value={row.value} aria-label="Forest cover percentage" />}
        {row && <a href={row.source_url} target="_blank" rel="noreferrer">Observation source</a>}
      </div>
    })}</div>}
    <div className="nation-two">
      <PlotPanel title="Historical observations" plots={data.historical} />
      <PlotPanel title="Seasonal rainfall distribution" plots={data.seasonal} bars />
    </div>
    <section className="ws-card nation-context"><h3>Contextual indicators</h3>
      {data.context.length ? <dl>{data.context.map(row => <div key={row.indicator}>
        <dt>{labels[row.indicator]}</dt><dd><strong>{number.format(row.value)} {row.unit}</strong></dd>
        <dd className="ws-muted">{row.period} · {row.spatial_resolution}</dd>
        <dd><a href={row.source_url} target="_blank" rel="noreferrer">Source</a></dd>
      </div>)}</dl> : <p className="ws-muted">No contextual indicators are recorded at this location.</p>}
    </section>
  </div>
}
