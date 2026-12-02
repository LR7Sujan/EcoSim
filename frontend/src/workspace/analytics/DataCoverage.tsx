import { useEffect, useState } from 'react'
import { Download } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { ErrorState, LoadingSkeleton } from '@/components/ui/feedback'
import { analyticsUrl, kindLabels, labels, number, useAnalytics, type CoveragePage, type CoverageSource, type Overview } from './api'
import './analytics.css'

const pageSize = 12

function SourceDetails({ id }: { id: string }) {
  const request = useAnalytics<CoverageSource[]>(`coverage/${encodeURIComponent(id)}/sources`)
  if (request.error) return <Button type="button" variant="outline" onClick={request.retry}>Retry source information</Button>
  if (!request.data) return <LoadingSkeleton label="Loading source information" />
  if (!request.data.length) return <p className="ws-muted">No source observations are recorded for this location.</p>
  return <ul className="nation-sources">{request.data.map((row, index) => <li key={index}>
    <a href={row.source_url} target="_blank" rel="noreferrer">{labels[row.indicator]} · {row.series}</a>
    <p className="ws-muted">{row.statistic.replaceAll('_', ' ')} · {row.spatial_resolution} · {row.quality.replaceAll('_', ' ')}</p>
    <details><summary>{row.periods.length} recorded period{row.periods.length === 1 ? '' : 's'} · {row.periods[0]}
      {row.periods.length > 1 && ` to ${row.periods.at(-1)}`}</summary><p>{row.periods.join(', ')}</p></details>
  </li>)}</ul>
}

function ImportHistory({ data }: { data: Overview }) {
  return <section className="ws-card nation-context">
    <h2>Dataset freshness and versions</h2>
    <p>Geography snapshot <strong>{data.geography_version}</strong></p>
    <p>Latest source publication <strong>{data.latest_publication ?? 'Unrecorded'}</strong></p>
    <p>Latest source retrieval <strong>{data.latest_retrieval ?? 'Unrecorded'}</strong></p>
    <p>Last successful dataset import <strong>{data.last_import ? new Date(data.last_import.imported_at).toLocaleString() : 'Unrecorded for this database'}</strong></p>
    <details>
      <summary>Observation dataset version history</summary>
      {data.versions.length ? <ul className="nation-versions">{data.versions.map(item =>
        <li key={item.id}>Revision {item.id} · {item.source} · {number.format(item.changed)} changed · {new Date(item.imported_at).toLocaleString()}</li>)}</ul>
        : <p className="ws-muted">No version events have been recorded yet.</p>}
      <p className="ws-muted">Shows the latest 20 successful imports that changed observations. Older databases record new events from this release onward.</p>
    </details>
  </section>
}

export default function DataCoverage() {
  const [level, setLevel] = useState('states')
  const [filter, setFilter] = useState('')
  const [query, setQuery] = useState('')
  const [offset, setOffset] = useState(0)
  const [open, setOpen] = useState('')
  useEffect(() => {
    const timer = window.setTimeout(() => { setQuery(filter.trim()); setOffset(0); setOpen('') }, 250)
    return () => window.clearTimeout(timer)
  }, [filter])
  const params = new URLSearchParams({ level, q: query, offset: String(offset), limit: String(pageSize) })
  const coverage = useAnalytics<CoveragePage>(`coverage?${params}`)
  const overview = useAnalytics<Overview>('overview')
  return <div className="nation-block">
    <header><h1>Data Coverage</h1><p className="ws-muted">See which indicators have records at each indexed location and trace them to their source. A linked station or grid record can cover a smaller area than its listed location.</p></header>
    <section className="ws-card nation-block" aria-label="Browse geographical coverage">
      <div className="nation-controls">
        <label className="ws-field">Geographical level
          <select value={level} onChange={event => { setLevel(event.target.value); setOffset(0); setOpen('') }}>
            <option value="national">India</option>
            <option value="states">States and union territories</option>
            <option value="districts">Current and Census districts</option>
            <option value="cities">Cities, towns and urban local bodies</option>
          </select>
        </label>
        <label className="ws-field">Filter by name or official code
          <input type="search" value={filter} maxLength={100} onChange={event => setFilter(event.target.value)} placeholder="e.g. Karnataka" />
        </label>
      </div>
      {coverage.error ? <ErrorState title="Could not load coverage" description="Try loading the location catalog again."
        action={<Button type="button" variant="outline" onClick={coverage.retry}>Try again</Button>} /> : coverage.data ? <>
        <p role="status" className="ws-muted">{number.format(coverage.data.total)} matching locations</p>
        <ul className="nation-rows">{coverage.data.items.map(row => <li key={row.id}>
          <div className="nation-row-title"><div><strong>{row.name}</strong>
            <p className="ws-muted">{kindLabels[row.kind]} · {row.id}</p></div>
            <span>{number.format(row.observations)} observations</span>
          </div>
          <p><strong>Available</strong> {row.available.map(key => labels[key]).join(', ') || 'None'}</p>
          <p className="ws-muted"><strong>Missing</strong> {row.missing.map(key => labels[key]).join(', ') || 'None'}</p>
          {!!row.observations && <details open={open === row.id} onToggle={event => {
            if (event.currentTarget.open) setOpen(row.id)
            else setOpen(previous => previous === row.id ? '' : previous)
          }}><summary>Sources and observation periods</summary>{open === row.id && <SourceDetails id={row.id} />}</details>}
        </li>)}</ul>
        <div className="nation-pager">
          <Button type="button" variant="outline" disabled={!offset} onClick={() => { setOffset(offset - pageSize); setOpen('') }}>Previous</Button>
          <Button type="button" variant="outline" disabled={offset + pageSize >= coverage.data.total}
            onClick={() => { setOffset(offset + pageSize); setOpen('') }}>Next</Button>
        </div>
      </> : <LoadingSkeleton label="Loading coverage" />}
    </section>
    {overview.data ? <ImportHistory data={overview.data} />
      : overview.error ? <ErrorState title="Could not load import history" description="Try loading the import log again."
          action={<Button type="button" variant="outline" onClick={overview.retry}>Try again</Button>} />
      : <div className="ws-card"><LoadingSkeleton label="Loading dataset version history" /></div>}
    <section className="ws-card nation-context" aria-labelledby="export-data-title">
      <h2 id="export-data-title">Download reviewed observations</h2>
      <p className="ws-muted">Exports contain the reviewed NASA POWER Bengaluru grid series, with source and attribution. Other sources remain available for inspection above.</p>
      <div className="nation-pager">
        <Button asChild variant="outline"><a href={analyticsUrl('export/csv')}><Download size={16} aria-hidden="true" /> Download CSV</a></Button>
        <Button asChild variant="outline"><a href={analyticsUrl('export/json')}><Download size={16} aria-hidden="true" /> Download JSON</a></Button>
      </div>
      <a href="https://power.larc.nasa.gov/docs/referencing/" target="_blank" rel="noreferrer">POWER citation and redistribution guidance</a>
    </section>
  </div>
}
