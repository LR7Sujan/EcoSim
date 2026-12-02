import { useEffect, useRef, useState, type FormEvent } from 'react'
import { Link } from 'react-router-dom'
import { Copy, GitCompareArrows, History as HistoryIcon, Pencil, Search, Trash2 } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { EmptyState, ErrorState, LoadingSkeleton } from '@/components/ui/feedback'
import { useToast } from '@/components/ui/toast'
import { getRegions, type Region } from '../data/api'
import { comparisonLink, deleteScenario, duplicateScenario, formatCreated, listScenarios, renameScenario, type ScenarioList, type ScenarioSummary } from './api'
import { HistoryDialog } from './HistoryDialogs'
import './history.css'

const PAGE_SIZE = 12

export function History() {
  const [regionOptions, setRegionOptions] = useState<Region[]>([])
  const [search, setSearch] = useState('')
  const [year, setYear] = useState('')
  const [region, setRegion] = useState('')
  const [sort, setSort] = useState<'newest' | 'oldest'>('newest')
  const [query, setQuery] = useState({ search: '', region: '', year: '', sort: 'newest' as 'newest' | 'oldest' })
  const [offset, setOffset] = useState(0)
  const [revision, setRevision] = useState(0)
  const [data, setData] = useState<ScenarioList | null>(null)
  const [error, setError] = useState('')
  const [filterError, setFilterError] = useState('')
  const [selected, setSelected] = useState<ScenarioSummary[]>([])
  const [dialog, setDialog] = useState<{ row: ScenarioSummary; action: 'rename' | 'delete' } | null>(null)
  const [pending, setPending] = useState('')
  const trigger = useRef<HTMLButtonElement | null>(null)
  const notify = useToast()

  useEffect(() => {
    const controller = new AbortController()
    getRegions(AbortSignal.any([controller.signal, AbortSignal.timeout(10000)]))
      .then(items => { if (!controller.signal.aborted) setRegionOptions(items) })
      .catch(() => { /* Saved regions can still be listed from storage. */ })
    return () => controller.abort()
  }, [])

  useEffect(() => {
    const controller = new AbortController()
    listScenarios({ ...query, limit: PAGE_SIZE, offset }, controller.signal).then(result => {
      if (controller.signal.aborted) return
      if (!result.items.length && offset > 0) setOffset(Math.max(0, Math.ceil(result.total / PAGE_SIZE) - 1) * PAGE_SIZE)
      else setData(result)
    }).catch(failure => {
      if (!controller.signal.aborted) setError(failure instanceof Error ? failure.message : 'Try again.')
    })
    return () => controller.abort()
  }, [query, offset, revision])

  function reload() {
    setError('')
    setData(null)
    setRevision(value => value + 1)
  }

  function filter(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (year && !/^[1-9]\d{3}$/.test(year)) {
      setFilterError('Enter a four-digit target year.')
      return
    }
    setFilterError('')
    setOffset(0)
    setQuery({ search: search.trim(), year, region, sort })
    reload()
  }

  function closeDialog() {
    setDialog(null)
    requestAnimationFrame(() => {
      if (trigger.current?.isConnected) trigger.current.focus()
      else document.getElementById('history-title')?.focus()
    })
  }

  async function duplicate(row: ScenarioSummary) {
    setPending(row.id)
    try {
      const copy = await duplicateScenario(row.id)
      notify(`Created ${copy.simulation.scenario_name}`)
      reload()
    } catch (failure) {
      notify(failure instanceof Error ? failure.message : 'Could not duplicate scenario')
    } finally {
      setPending('')
    }
  }

  const choices = new Map(regionOptions.map(item => [item.id, item.name]))
  for (const item of data?.items ?? []) choices.set(item.region, item.region_name)
  if (region && !choices.has(region)) choices.set(region, region)
  const selectedRegion = selected[0]?.region

  return (
    <div className="scenario-history">
      <header className="history-header">
        <span className="ws-icon"><HistoryIcon size={22} aria-hidden="true" /></span>
        <div><h1 id="history-title" tabIndex={-1}>Simulation History</h1>
          <p className="ws-muted">Open saved results, organize your runs, or select scenarios to compare.</p></div>
      </header>
      <form className="ws-card history-filters" onSubmit={filter} noValidate>
        <div className="ws-field"><label htmlFor="history-search">Scenario name</label>
          <input id="history-search" type="search" placeholder="Search by name" maxLength={120} value={search} onChange={event => setSearch(event.target.value)} /></div>
        <div className="ws-field"><label htmlFor="history-region">Region</label>
          <select id="history-region" value={region} onChange={event => setRegion(event.target.value)}>
            <option value="">All regions</option>
            {[...choices].map(([value, label]) => <option value={value} key={value}>{label}</option>)}
          </select></div>
        <div className="ws-field"><label htmlFor="history-year">Target year</label>
          <input id="history-year" type="number" min={1000} max={9999} value={year} placeholder="Any year" onChange={event => setYear(event.target.value)} /></div>
        <div className="ws-field"><label htmlFor="history-sort">Sort by date</label>
          <select id="history-sort" value={sort} onChange={event => setSort(event.target.value === 'oldest' ? 'oldest' : 'newest')}>
            <option value="newest">Newest first</option><option value="oldest">Oldest first</option>
          </select></div>
        <Button type="submit"><Search size={16} aria-hidden="true" /> Apply filters</Button>
        {filterError && <p role="alert" className="history-filter-error">{filterError}</p>}
      </form>

      {selectedRegion && (
        <div className="ws-card history-selection">
          <p role="status">{selected.length} selected · {selected[0].region_name}</p>
          <div className="history-row-actions">
            <Button asChild><Link to={comparisonLink(selectedRegion, selected.map(item => item.id))}><GitCompareArrows size={16} aria-hidden="true" /> Compare selected</Link></Button>
            <Button type="button" variant="outline" onClick={() => setSelected([])}>Clear selection</Button>
          </div>
        </div>
      )}

      {error ? <ErrorState title="Could not load simulation history" description={error}
        action={<Button type="button" variant="outline" onClick={reload}>Try again</Button>} /> : !data ? (
        <div className="ws-card"><LoadingSkeleton label="Loading simulation history" /></div>
      ) : !data.items.length ? (
        <div className="ws-card"><EmptyState title={query.search || query.region || query.year ? 'No matching scenarios' : 'No saved scenarios yet'}
          description={query.search || query.region || query.year ? 'Try searching with fewer filters.' : 'Run a simulation and choose Save Scenario to keep the result here.'}
          action={<Button asChild variant="outline"><Link to="/app/simulator">Open Scenario Simulator</Link></Button>} /></div>
      ) : (
        <section aria-label="Saved simulations" className="history-list">
          {data.items.map(row => {
            const isSelected = selected.some(item => item.id === row.id)
            return (
              <article className="ws-card history-entry" key={row.id}>
                <label className="history-check">
                  <input type="checkbox" checked={isSelected}
                    disabled={!isSelected && (!!selectedRegion && selectedRegion !== row.region || selected.length >= 4)}
                    onChange={() => setSelected(previous => isSelected ? previous.filter(item => item.id !== row.id) : [...previous, row])} />
                  <span className="sr-only">Select {row.scenario_name} for comparison</span>
                </label>
                <div className="history-entry-title">
                  <h2><Link to={`/app/history/${row.id}`}>{row.scenario_name}</Link></h2>
                  <p className="ws-muted">{row.region_name} · Target year {row.target_year} · {formatCreated(row.created_at)}</p>
                </div>
                <div className="history-row-actions">
                  <Button asChild variant="outline"><Link to={`/app/history/${row.id}`}>Open</Link></Button>
                  <button type="button" className="ws-icon-button" aria-label={`Rename ${row.scenario_name}`}
                    onClick={event => { trigger.current = event.currentTarget; setDialog({ row, action: 'rename' }) }}><Pencil size={17} aria-hidden="true" /></button>
                  <button type="button" className="ws-icon-button" aria-label={`Duplicate ${row.scenario_name}`}
                    disabled={!!pending} onClick={() => void duplicate(row)}><Copy size={17} aria-hidden="true" /></button>
                  <button type="button" className="ws-icon-button" aria-label={`Delete ${row.scenario_name}`}
                    onClick={event => { trigger.current = event.currentTarget; setDialog({ row, action: 'delete' }) }}><Trash2 size={17} aria-hidden="true" /></button>
                </div>
              </article>
            )
          })}
          <div className="history-selection">
            <p className="ws-muted">{offset + 1}–{offset + data.items.length} of {data.total}</p>
            <div className="history-row-actions">
              <Button type="button" variant="outline" disabled={offset === 0} onClick={() => { setData(null); setOffset(value => value - PAGE_SIZE) }}>Previous</Button>
              <Button type="button" variant="outline" disabled={offset + PAGE_SIZE >= data.total} onClick={() => { setData(null); setOffset(value => value + PAGE_SIZE) }}>Next</Button>
            </div>
          </div>
        </section>
      )}

      {dialog && <HistoryDialog key={dialog.row.id + dialog.action} row={dialog.row} action={dialog.action} onClose={closeDialog}
        onConfirm={async name => {
          if (dialog.action === 'rename') {
            const renamed = await renameScenario(dialog.row.id, name)
            setSelected(previous => previous.map(item => item.id === renamed.id ? { ...item, scenario_name: name } : item))
            notify('Scenario renamed')
          } else {
            await deleteScenario(dialog.row.id)
            setSelected(previous => previous.filter(item => item.id !== dialog.row.id))
            notify('Scenario deleted')
          }
          reload()
        }} />}
    </div>
  )
}
