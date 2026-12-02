import { ArrowRight, BookOpen, CalendarDays, FlaskConical, MapPin, ShieldCheck } from 'lucide-react'
import { Link } from 'react-router-dom'
import { Button } from '@/components/ui/button'
import { EmptyState, ErrorState, LoadingSkeleton } from '@/components/ui/feedback'
import { indicatorInfo } from '../data/indicators'
import { periodLabel, qualityLabels } from '../data/observations'
import type { Baseline, Indicator } from '../data/api'
import { DashboardMetrics, dashboardIndicators } from './DashboardMetrics'
import { lazy, Suspense } from 'react'
import { useDashboardData } from './useDashboardData'
import { RecentScenarios } from '../history/RecentScenarios'
import { useStudyLocation } from '../location/LocationContext'
import { NationalOverview, MapPreview } from '../analytics/NationalOverview'
import { RegionalAnalytics } from '../analytics/RegionalAnalytics'
import { kindLabels, useAnalytics, type Overview, type RegionData } from '../analytics/api'
import '../analytics/analytics.css'
import './dashboard.css' 

const DashboardCharts = lazy(() => import('./DashboardCharts').then(module => ({ default: module.DashboardCharts })))

const explanations: Record<Indicator, string> = {
  temperature: 'How warm the air is on average over a year. A temperature proxy estimates that value using available measurements.',
  rainfall: 'The total rain that falls in a year. A rainfall normal averages those yearly totals over a longer period.',
  forest_cover: 'The share of the assessed area classified as forest cover.',
}

function DatasetSummary({ data }: { data: Baseline }) {
  const rows = Object.values(data.baseline)
  const periods = [...new Set(rows.map(row => periodLabel(row.observation_period)))]
  const qualities = [...new Set(rows.map(row => qualityLabels[row.data_quality]))]
  return (
    <dl className="analytics-summary">
      <div>
        <CalendarDays size={18} aria-hidden="true" />
        <div><dt>Baseline observation periods</dt><dd>{periods.join(' · ') || 'Unavailable'}</dd></div>
      </div>
      <div>
        <ShieldCheck size={18} aria-hidden="true" />
        <div><dt>Dataset quality</dt><dd>{qualities.join(' · ') || 'Unavailable'}</dd></div>
      </div>
    </dl>
  )
}

export function Dashboard() {
  const { place, availability } = useStudyLocation()
  const region = availability?.baseline_registered ? availability.region_id : ''
  const { data, error, retry } = useDashboardData(region)

  const national = useAnalytics<Overview>('overview')
  const selected = useAnalytics<RegionData>(place ? `regions/${encodeURIComponent(place.id)}` : '')

  return (
    <div className="analytics">
      <section className="analytics-hero" aria-labelledby="analytics-title">
        <div>
          <p className="analytics-region"><MapPin size={16} aria-hidden="true" /> {place?.name ?? 'Study location'}</p>
          <h1 id="analytics-title">Welcome to EcoSim</h1>
          <p>Explore India’s environmental data and see what is available for your study location.</p>
          <Button asChild className="analytics-start"><Link to="/app/simulator"><FlaskConical size={17} aria-hidden="true" /> Quick Start Simulation <ArrowRight size={17} aria-hidden="true" /></Link></Button>
        </div>
      </section>
      {national.data ? <NationalOverview data={national.data} /> : national.error
        ? <ErrorState title="Could not load the national overview" description="Try loading the catalog counts again."
            action={<Button type="button" variant="outline" onClick={national.retry}>Try again</Button>} />
        : <div className="ws-card"><LoadingSkeleton label="Loading national overview" /></div>}
      <MapPreview />

      <section className="nation-block" aria-labelledby="regional-overview">
        <header className="nation-section-heading"><div>
          <h2 id="regional-overview">{place ? `${place.name} overview` : 'Regional overview'}</h2>
          {place && <p className="ws-muted">{[...place.parents.map(parent => parent.name), kindLabels[place.kind]].filter(Boolean).join(' · ')}</p>}
        </div></header>
        {!place ? <div className="ws-card"><EmptyState title="Choose a study location" description="Browse India, states, districts and cities using the location picker." /></div>
          : selected.error ? <ErrorState title="Could not load regional analytics" description="Try loading this location again."
              action={<Button type="button" variant="outline" onClick={selected.retry}>Try again</Button>} />
          : selected.data ? <RegionalAnalytics key={place.id} data={selected.data} legacy={!!data} />
          : <div className="ws-card"><LoadingSkeleton label="Loading regional analytics" /></div>}
        {error && <ErrorState title="Could not load the original study baseline" description="Try loading the separate study dataset again."
              action={<Button type="button" variant="outline" onClick={retry}>Try again</Button>} />}
        {data && <section className="analytics-content" aria-label="Registered study baseline">
          <h3>Registered study baseline</h3>
          <DatasetSummary data={data} />
          <DashboardMetrics data={data} />
          <Suspense fallback={<LoadingSkeleton label="Loading registered baseline charts" />}><DashboardCharts data={data} /></Suspense>
        </section>}
      </section>

      <div className="analytics-bottom">
        <section className="ws-card analytics-explain" aria-labelledby="analytics-glossary">
          <h2 id="analytics-glossary">What the indicators mean</h2>
          <dl>
            {dashboardIndicators.map(indicator => (
              <div key={indicator}><dt>{indicatorInfo[indicator].label}</dt><dd>{explanations[indicator]}</dd></div>
            ))}
          </dl>
          <div className="analytics-links">
            <Link to="/app/data"><BookOpen size={16} aria-hidden="true" /> View environmental data</Link>
            <Link to="/#dashboard">View indicator guide</Link>
          </div>
        </section>
        {selected.data && <RecentScenarios key={selected.data.location.id} regions={selected.data.history_region_ids} />}
      </div>
    </div>
  )
}
