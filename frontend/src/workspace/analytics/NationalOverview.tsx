import { lazy, Suspense, useState } from 'react'
import { ArrowUpRight, Database, Flag, MapPin, Building2 } from 'lucide-react'
import { Link } from 'react-router-dom'
import { motion, useReducedMotion } from 'framer-motion'
import { AnimatedValue } from '@/components/ui/animated-value'
import { MetricCard, LoadingSkeleton } from '@/components/ui/feedback'
import { number, type Overview } from './api'

const IndiaMap = lazy(() => import('../map/IndiaMap'))

export function NationalOverview({ data }: { data: Overview }) {
  const reduce = useReducedMotion()
  const count = (kind: string) => data.indexed[kind] ?? 0
  const covered = (kind: string) => data.covered[kind] ?? 0
  const cards = [
    { label: 'States and union territories', value: count('state') + count('union_territory'), icon: Flag,
      detail: `${count('state')} states · ${count('union_territory')} union territories · ${covered('state') + covered('union_territory')} with data` },
    { label: 'Current districts indexed', value: count('district'), icon: MapPin,
      detail: `${covered('district')} with data · ${number.format(count('historic_district'))} Census-era districts catalogued separately` },
    { label: 'Cities and towns indexed', value: count('town'), icon: Building2,
      detail: `${covered('town')} with data · Census town records · ${number.format(count('urban_body'))} separate urban local bodies` },
    { label: 'Environmental observations', value: data.observations, icon: Database,
      detail: `Across ${number.format(Object.values(data.covered).reduce((sum, n) => sum + n, 0))} indexed locations, including point and grid records` },
  ]
  return <section className="nation-block" aria-labelledby="national-overview">
    <header className="nation-section-heading">
      <div><h2 id="national-overview">India at a glance</h2><p className="ws-muted">Live counts from the geography and environmental catalogs.</p></div>
      <Link to="/app/coverage">Explore data coverage <ArrowUpRight size={16} aria-hidden="true" /></Link>
    </header>
    <div className="nation-grid">
      {cards.map((card, index) => <motion.div key={card.label} initial={reduce ? false : { opacity: 0, y: 7 }}
        animate={{ opacity: 1, y: 0 }} transition={{ duration: reduce ? 0 : .22, delay: reduce ? 0 : .04 * index }}>
        <MetricCard title={card.label} value={<AnimatedValue value={card.value} unit="" />} icon={card.icon} description={card.detail} />
      </motion.div>)}
    </div>
    <dl className="analytics-summary nation-freshness">
      <div><div><dt>Latest source retrieval</dt><dd>{data.latest_retrieval ?? 'Unrecorded'}</dd></div></div>
      <div><div><dt>Last successful import</dt><dd>{data.last_import ? new Date(data.last_import.imported_at).toLocaleString() : 'Unrecorded for this database'}</dd></div></div>
    </dl>
  </section>
}

export function MapPreview() {
  const [open, setOpen] = useState(false)
  return <details className="ws-card nation-map" onToggle={event => setOpen(event.currentTarget.open)}>
    <summary>Explore the India map preview</summary>
    {open && <Suspense fallback={<LoadingSkeleton label="Loading map preview" />}><IndiaMap preview /></Suspense>}
  </details>
}
