import { useEffect, useState, type FormEvent } from 'react'
import { Bar, BarChart, CartesianGrid, Legend, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { motion, useReducedMotion } from 'framer-motion'
import { Button } from '@/components/ui/button'
import { EmptyState, ErrorState, LoadingSkeleton } from '@/components/ui/feedback'
import { geography, type Place, type PlacePage } from '../location/LocationContext'
import { indicators, formatValue } from './presentation'
import { getGeographicComparison, type GeographicMode, type GeographicData } from './api'
import { ComparisonExport } from './ComparisonExport'

const PAGE = 12
const scopes = { city: 'cities', district: 'districts', state: 'states' } as const
const colors = ['#0b806b', '#4f80cf', '#a25bbe', '#bc6d28']
const accents = { temperature: '#be6630', rainfall: '#287bbd', forest_cover: '#268355' }

type Search = { key: string; data?: PlacePage }
export function GeographicComparison({ mode }: { mode: GeographicMode }) {
  const [selected, setSelected] = useState<Place[]>([])
  const [query, setQuery] = useState('')
  const [offset, setOffset] = useState(0)
  const [retry, setRetry] = useState(0)
  const [search, setSearch] = useState<Search>()
  const [period, setPeriod] = useState('')
  const [result, setResult] = useState<{ data?: GeographicData; error?: string; request: { mode: GeographicMode; regions: string[]; period?: string } }>()
  const [loading, setLoading] = useState(false)
  const key = JSON.stringify([mode, query, offset, retry])
  const page = search?.key === key ? search.data : undefined
  const [controller, setController] = useState<AbortController>()
  useEffect(() => () => controller?.abort(), [controller])

  useEffect(() => {
    if (query.trim().length < 2) return
    const abort = new AbortController()
    const timer = window.setTimeout(() => {
      const params = new URLSearchParams({ q: query.trim(), scope: scopes[mode], limit: String(PAGE), offset: String(offset) })
      geography<PlacePage>(`search?${params}`, abort.signal)
        .then(data => { if (!abort.signal.aborted) setSearch({ key, data }) })
        .catch(() => { if (!abort.signal.aborted) setSearch({ key }) })
    }, 250)
    return () => { clearTimeout(timer); abort.abort() }
  }, [key, mode, offset, query])

  function clearResult() {
    controller?.abort()
    setLoading(false)
    setResult(undefined)
  }

  function toggle(place: Place) {
    clearResult()
    setSelected(previous => previous.some(item => item.id === place.id)
      ? previous.filter(item => item.id !== place.id) : previous.length < 4 ? [...previous, place] : previous)
  }

  async function run(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (selected.length < 2) return
    const next = new AbortController()
    setController(next)
    const request = { mode, regions: selected.map(place => place.id), ...(period.trim() ? { period: period.trim() } : {}) }
    setLoading(true)
    setResult(undefined)
    try {
      const data = await getGeographicComparison(request, AbortSignal.any([next.signal, AbortSignal.timeout(15000)]))
      if (!next.signal.aborted) setResult({ request, data })
    } catch (error) {
      if (!next.signal.aborted) setResult({ request, error: error instanceof Error ? error.message : 'Comparison unavailable.' })
    } finally { if (!next.signal.aborted) setLoading(false) }
  }

  return (
    <>
      <section className="ws-card national-comparison-controls" aria-label="Regional comparison controls">
        <h2>Choose 2–4 locations</h2>
        <p className="ws-muted">The first location is the reference. Changing the selection clears the results.</p>
        <div className="ws-field">
          <label htmlFor="compare-region-query">Search {mode === 'state' ? 'states and union territories' : mode === 'district' ? 'districts' : 'cities and towns'}</label>
          <input id="compare-region-query" type="search" value={query} maxLength={100} placeholder="Enter a place name"
            onChange={event => { setQuery(event.target.value); setOffset(0) }} autoComplete="off" />
        </div>
        {query.trim().length >= 2 && <div>
          {page ? <>
            <p role="status" className="ws-muted">{page.total ? `${offset + 1}–${offset + page.items.length} of ${page.total}` : 'No matching locations.'}</p>
            <ul className="national-comparison-search">
              {page.items.map(place => {
                const chosen = selected.some(item => item.id === place.id)
                return <li key={place.id}>
                  <Button type="button" variant="outline" aria-pressed={chosen} disabled={selected.length >= 4 && !chosen}
                    onClick={() => toggle(place)}>
                    {place.name} · {place.kind.replaceAll('_', ' ')} · {place.parents.filter(item => item.kind !== 'country').map(item => item.name).join(' / ') || place.id}
                  </Button>
                </li>
              })}
            </ul>
            {page.total > PAGE && <div className="cmp-actions">
              <Button type="button" variant="outline" disabled={!offset} onClick={() => setOffset(offset - PAGE)}>Previous</Button>
              <Button type="button" variant="outline" disabled={offset + PAGE >= page.total} onClick={() => setOffset(offset + PAGE)}>Next</Button>
            </div>}
          </> : search?.key === key ? <ErrorState title="Location search unavailable" description="Try the search again."
            action={<Button type="button" variant="outline" onClick={() => setRetry(value => value + 1)}>Retry search</Button>} />
            : <LoadingSkeleton label="Searching locations" />}
        </div>}
        <ul className="national-comparison-search" aria-label="Selected locations">
          {selected.map((place, index) => <li key={place.id}><Button type="button" variant="outline" onClick={() => toggle(place)}>
            Remove {place.name}{index === 0 ? ' (reference)' : ''}
          </Button></li>)}
        </ul>
        <form onSubmit={run} className="national-comparison-form">
          <div className="ws-field">
            <label htmlFor="compare-period">Observation period (optional)</label>
            <input id="compare-period" type="text" placeholder="e.g. 2021 or 1991/2020" value={period}
              maxLength={9} onChange={event => { clearResult(); setPeriod(event.target.value) }} />
          </div>
          <Button type="submit" disabled={selected.length < 2 || loading}>Compare locations</Button>
        </form>
      </section>
      {loading && <div className="ws-card"><LoadingSkeleton label="Comparing observations" /></div>}
      {result?.error && <ErrorState title="Could not compare locations" description={result.error} />}
      {result?.data && <>
        <ComparisonExport path="geographic-comparison" request={result.request} />
        <RegionalResults data={result.data} />
      </>}
      {!loading && !result && <div className="ws-card"><EmptyState title="Select locations to compare"
        description="Compatible indicators show side-by-side values and differences. Other records appear for context." /></div>}
    </>
  )
}

function RegionalResults({ data }: { data: GeographicData }) {
  const reduce = useReducedMotion()
  const names = Object.fromEntries(data.regions.map(region => [region.id, region.name]))
  return (
    <>
      <section className="ws-card cmp-provenance">
        <h2>Comparison summary</h2>
        <p className="ws-muted">Reference: {data.regions[0].name}. Absolute differences retain their units. Forest cover changes use percentage points. Relative differences are unavailable when the reference is zero.</p>
        <ul>{data.indicators.map(section => <li key={section.indicator}>
          <strong>{indicators.find(item => item.id === section.indicator)?.short}:</strong> {section.warning ?? `Comparable observations for ${section.values[0].period}.`}
        </li>)}</ul>
      </section>
      <div className="cmp-cards">
        {data.regions.map((region, index) => <motion.article key={region.id} className="ws-card cmp-card"
          initial={{ opacity: 0, y: reduce ? 0 : 6 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: reduce ? 0 : 0.24, delay: reduce ? 0 : index * 0.04 }}>
          <h3>{region.name}{index === 0 ? ' · Reference' : ''}</h3>
          <p className="ws-muted">{region.context || region.kind.replaceAll('_', ' ')} · {region.id}</p>
          <dl>{data.indicators.map(section => {
            const value = section.values[index]
            return <div key={section.indicator}><dt>{indicators.find(item => item.id === section.indicator)?.short}</dt>
              <dd>{value.value === null ? 'Unavailable' : `${formatValue(value.value)} ${value.unit}`}</dd>
              {value.value !== null && !section.comparable && <dt>Context only</dt>}
            </div>
          })}</dl>
        </motion.article>)}
      </div>
      {data.indicators.map(section => {
        const title = indicators.find(item => item.id === section.indicator)?.label
        const values = section.values.map(row => ({ name: names[row.region_id], value: row.value === null ? null : Number(row.value) }))
        const trend = section.trend.map(point => ({ period: point.period, ...Object.fromEntries(
          Object.entries(point.values).map(([key, value]) => [key, Number(value)])) }))
        return <section key={section.indicator} className="ws-card national-comparison-indicator">
          <h2>{title}</h2>
          {section.warning && <p className="ws-muted">{section.warning}</p>}
          {section.comparable && <div aria-label={`${title} comparison chart`} className="national-comparison-chart">
            <ResponsiveContainer width="100%" height="100%" minWidth={0}>
              <BarChart data={values} margin={{ top: 12, right: 18, bottom: 10, left: 8 }}>
                <CartesianGrid vertical={false} stroke="var(--ws-border)" />
                <XAxis dataKey="name" tick={{ fill: 'var(--ws-muted)', fontSize: 11 }} />
                <YAxis tick={{ fill: 'var(--ws-muted)', fontSize: 11 }} unit={section.values[0].unit ?? undefined}
                  domain={[min => Math.min(0, min), max => Math.max(0, max)]} />
                <Tooltip contentStyle={{ background: 'var(--ws-surface)', color: 'var(--ws-text)', borderColor: 'var(--ws-border)' }} />
                <Bar name={title} dataKey="value" fill={accents[section.indicator]} radius={[4, 4, 0, 0]}
                  isAnimationActive={!reduce} animationDuration={340} maxBarSize={68} />
              </BarChart>
            </ResponsiveContainer>
          </div>}
          <div className="cmp-table-scroll" tabIndex={0} role="region" aria-label={`${title} observation table`}>
            <table className="cmp-table">
              <thead><tr>{['Location', 'Value', 'Period', 'Absolute difference', 'Relative difference', 'Source and coverage'].map(label => <th key={label} scope="col">{label}</th>)}</tr></thead>
              <tbody>{section.values.map(row => <tr key={row.region_id}>
                <th scope="row">{names[row.region_id]}</th>
                <td>{row.value === null ? 'Unavailable' : `${formatValue(row.value)} ${row.unit}`}</td>
                <td>{row.period ?? '—'}</td>
                <td>{row.difference ? `${formatValue(row.difference.absolute_change, true)} ${row.difference.absolute_unit}` : '—'}</td>
                <td>{row.difference?.relative_change_percent != null ? `${formatValue(row.difference.relative_change_percent, true)}%` : '—'}</td>
                <td>{row.source_url ? <a href={row.source_url} target="_blank" rel="noreferrer">{row.source}</a> : row.source ?? '—'} {row.coverage && <p>{row.coverage}</p>}{row.methodology && <p className="ws-muted">{row.methodology}</p>}</td>
              </tr>)}</tbody>
            </table>
          </div>
          {trend.length > 0 && <>
            <h3>Shared historical observations</h3>
            <p className="ws-muted">Only matching years and measurement definitions are shown.</p>
            <div className="national-comparison-chart">
              <ResponsiveContainer width="100%" height="100%" minWidth={0}>
                <LineChart data={trend}>
                  <CartesianGrid stroke="var(--ws-border)" />
                  <XAxis dataKey="period" tick={{ fill: 'var(--ws-muted)', fontSize: 11 }} />
                  <YAxis unit={section.trend[0].unit} tick={{ fill: 'var(--ws-muted)', fontSize: 11 }} />
                  <Tooltip contentStyle={{ background: 'var(--ws-surface)', borderColor: 'var(--ws-border)' }} /><Legend />
                  {data.regions.map((region, index) => <Line key={region.id} name={region.name} dataKey={region.id}
                    stroke={colors[index]} strokeWidth={2} isAnimationActive={!reduce} animationDuration={340} />)}
                </LineChart>
              </ResponsiveContainer>
            </div>
          </>}
        </section>
      })}
    </>
  )
}
