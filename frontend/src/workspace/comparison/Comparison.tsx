import { useEffect, useMemo, useState } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import { GitCompareArrows, RotateCcw } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { EmptyState, ErrorState, LoadingSkeleton } from '@/components/ui/feedback'
import { useToast } from '@/components/ui/toast'
import { useStudyLocation } from '../location/LocationContext'
import { useCurrentScenario } from '../simulator/current-scenario'
import { getComparison, type ComparisonData, type ComparisonId, type ComparisonRequest, type GeographicMode } from './api'
import { ComparisonResults } from './ComparisonResults'
import { GeographicComparison } from './GeographicComparison'
import { ComparisonExport } from './ComparisonExport'
import { choices, defaultSelection } from './presentation'
import { listScenarios, type ScenarioSummary } from '../history/api'
import './comparison.css'

function timedSignal(controller: AbortController) {
  return AbortSignal.any([controller.signal, AbortSignal.timeout(10000)])
}

const modes = [
  ['scenarios', 'Scenario versus scenario'],
  ['city', 'City versus city'],
  ['district', 'District versus district'],
  ['state', 'State or UT versus state or UT'],
  ['baseline', 'Baseline versus hypothetical'],
] as const
type Mode = typeof modes[number][0]

export function Comparison() {
  const [mode, setMode] = useState<Mode>('scenarios')
  return <div className="comparison">
    <header className="cmp-header">
      <span className="ws-icon"><GitCompareArrows size={23} aria-hidden="true" /></span>
      <div><h1>Scenario Comparison</h1><p className="ws-muted">Compare hypothetical scenarios or compatible observations across India.</p></div>
    </header>
    <div className="ws-card national-comparison-mode" role="group" aria-label="Comparison mode">
      {modes.map(([id, label]) => <Button key={id} type="button" variant={mode === id ? 'default' : 'outline'}
        aria-pressed={mode === id} onClick={() => setMode(id)}>{label}</Button>)}
    </div>
    {mode === 'scenarios' || mode === 'baseline'
      ? <ScenarioComparison key={mode} baselineOnly={mode === 'baseline'} />
      : <GeographicComparison key={mode} mode={mode as GeographicMode} />}
  </div>
}

function ScenarioComparison({ baselineOnly }: { baselineOnly: boolean }) {
  const { custom } = useCurrentScenario()
  const [params, setParams] = useSearchParams()
  const [initialRegion] = useState(() => {
    const value = params.get('region') ?? ''
    return value.length <= 80 && /^[a-z0-9]+(?:-[a-z0-9]+)*$/.test(value) ? value : ''
  })
  const [saved, setSaved] = useState(() => [...new Set(params.getAll('saved').filter(id => /^[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}$/i.test(id)))].slice(0, baselineOnly ? 1 : 4))
  const [savedOptions, setSavedOptions] = useState<{ region: string; items: ScenarioSummary[]; error?: boolean } | null>(null)
  const notify = useToast()
  const { place, availability } = useStudyLocation()
  const region = initialRegion || (availability?.region_id ?? place?.id ?? '')
  const [selected, setSelected] = useState<ComparisonId[]>(() => saved.length ? saved.length === 4 ? [] : ['baseline'] : baselineOnly ? ['baseline', 'moderate'] : defaultSelection(!!custom))
  const [compareAttempt, setCompareAttempt] = useState(0)
  const [result, setResult] = useState<{
    request: ComparisonRequest; data?: ComparisonData; error?: string; attempt: number
  } | null>(null)
  const selectedCustom = custom && custom.region === region ? custom : null

  const count = selected.filter(id => id !== 'custom' || selectedCustom).length + saved.length

  const request = useMemo<ComparisonRequest | null>(() => {
    const scenarios = selected.filter(id => id !== 'custom' || selectedCustom !== null)
    return region && (baselineOnly ? scenarios.length + saved.length === 2 : scenarios.length + saved.length > 0)
      ? { region, scenarios, custom: scenarios.includes('custom') ? selectedCustom : null, saved_ids: saved }
      : null
  }, [region, selected, selectedCustom, saved, baselineOnly])

  useEffect(() => {
    if (!region) return
    const controller = new AbortController()
    listScenarios({ region, limit: 100 }, controller.signal).then(data => {
      if (!controller.signal.aborted) setSavedOptions({ region, items: data.items })
    }).catch(() => {
      if (!controller.signal.aborted) setSavedOptions({ region, items: [], error: true })
    })
    return () => controller.abort()
  }, [region])

  useEffect(() => {
    if (!request) return
    const controller = new AbortController()
    getComparison(request, timedSignal(controller)).then(data => {
      if (!controller.signal.aborted) setResult({ request, data, attempt: compareAttempt })
    }).catch(error => {
      if (!controller.signal.aborted) setResult({
        request, error: error instanceof Error ? error.message : 'The comparison could not load.', attempt: compareAttempt,
      })
    })
    return () => controller.abort()
  }, [request, compareAttempt])

  const current = result?.request === request && result.attempt === compareAttempt ? result : null
  const shown = request && !current?.error && result?.request.region === request.region ? result.data : undefined
  const loading = !!request && !current

  function toggle(id: ComparisonId) {
    if (baselineOnly) {
      if (id === 'baseline') return
      if (saved.length) updateSaved([], region)
      setSelected(selected.includes(id) ? ['baseline'] : ['baseline', id])
      return
    }
    if (count >= 4 && !selected.includes(id)) return
    setSelected(previous => {
      const next = previous.includes(id) ? previous.filter(item => item !== id) : [...previous, id]
      return choices.map(choice => choice.id).filter(item => next.includes(item))
    })
  }

  function updateSaved(ids: string[], studyRegion: string) {
    if (baselineOnly && ids.length) setSelected(['baseline'])
    setSaved(baselineOnly ? ids.slice(-1) : ids)
    if (baselineOnly) return
    const next = new URLSearchParams()
    if (ids.length) next.set('region', studyRegion)
    for (const id of ids) next.append('saved', id)
    setParams(next, { replace: true })
  }

  function reset() {
    updateSaved([], region)
    setSelected(baselineOnly ? ['baseline', 'moderate'] : defaultSelection(!!selectedCustom))
    setCompareAttempt(value => value + 1)
    notify('Comparison reset')
  }

  return (
    <>
      <section className="ws-card cmp-controls" aria-label="Comparison settings">
        <p className="ws-muted">{initialRegion ? 'Comparing the location carried by the saved scenario link.' : 'Comparisons use the selected study location.'}</p>
        <div className="cmp-actions">
          <Button variant="outline" type="button" onClick={reset} disabled={!region}><RotateCcw size={16} aria-hidden="true" /> Reset Comparison</Button>
        </div>
        <fieldset className="cmp-choices">
          <legend>Scenarios to show</legend>
          <div>
            {choices.map(({ id, label }) => (
              <label className="cmp-choice" key={id}>
                <input type="checkbox" checked={selected.includes(id) && (id !== 'custom' || !!selectedCustom)}
                  disabled={!region || (id === 'custom' && !selectedCustom) || (baselineOnly && id === 'baseline')
                    || (!baselineOnly && count >= 4 && !selected.includes(id))} onChange={() => toggle(id)} />
                {label}
              </label>
            ))}
          </div>
        </fieldset>
        <div className="cmp-help ws-muted">
          <p>Best, moderate and worst are hypothetical presets. They illustrate different assumptions.</p>
          {selectedCustom
            ? <p>Current custom: <strong>{selectedCustom.scenario_name}</strong> ({selectedCustom.target_year}). Its assumptions are rerun on the shared baseline.</p>
            : <p>{custom ? 'The current custom scenario belongs to another region.' : <>Run a custom scenario in the <Link to="/app/simulator">Scenario Simulator</Link> to add it here.</>}</p>}
          <details className="cmp-saved" open={saved.length > 0 || undefined}>
            <summary>Saved scenarios{saved.length ? ` · ${saved.length} selected` : ''}</summary>
            {savedOptions?.region !== region ? <p>Loading saved scenarios…</p> : savedOptions?.error ? <p>Could not load saved scenarios.</p> : (
              <>
                {!savedOptions?.items.length && <p>No saved scenarios for this region yet.</p>}
                <div className="cmp-saved-options">
                  {savedOptions?.items.map(item => (
                    <label className="cmp-choice" key={item.id}>
                      <input type="checkbox" checked={saved.includes(item.id)} disabled={!saved.includes(item.id) && !baselineOnly && count >= 4}
                        onChange={() => updateSaved(saved.includes(item.id) ? saved.filter(id => id !== item.id) : [...saved, item.id], region)} />
                      <span>{item.scenario_name} · {item.target_year}</span>
                    </label>
                  ))}
                </div>
              </>
            )}
            {saved.filter(id => !savedOptions?.items.some(item => item.id === id)).map((id, index) => (
              <button className="cmp-remove-saved" type="button" key={id} onClick={() => updateSaved(saved.filter(item => item !== id), region)}>
                Remove selected saved run {index + 1}
              </button>
            ))}
            <p>{baselineOnly ? 'Choose one hypothetical scenario.' : 'Choose up to four entries that share the same baseline.'} <Link to="/app/history">Open Simulation History</Link></p>
          </details>
        </div>
      </section>

      {current?.error ? <ErrorState title="Could not compare scenarios" description={current.error}
          action={<Button type="button" variant="outline" onClick={() => setCompareAttempt(value => value + 1)}>Try again</Button>} />
        : <>
          {loading && (shown ? <p className="ws-muted cmp-updating" role="status">Updating comparison…</p> : <div className="ws-card"><LoadingSkeleton label="Loading comparison values" /></div>)}
          {shown && <>
            {shown.issues.map(issue => (
              <ErrorState key={issue.scenario} title={`${choices.find(choice => choice.id === issue.scenario)?.label ?? issue.scenario} is unavailable`}
                description={issue.message} />
            ))}
            {current?.data && request && !!shown.columns.length && <ComparisonExport path="comparison" request={request} />}
            <ComparisonResults data={shown} />
          </>}
          {!loading && !request && <div className="ws-card"><EmptyState title={region ? 'Select a scenario' : 'No simulation baseline selected'}
            description={region ? 'Choose scenarios to compare.' : place ? 'This location needs a complete baseline for a new comparison.' : 'Choose a study location using the picker.'} /></div>}
        </>}
    </>
  )
}
