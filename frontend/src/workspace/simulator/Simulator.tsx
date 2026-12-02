import { useEffect, useRef, useState, type FormEvent } from 'react'
import { FlaskConical } from 'lucide-react'
import { ErrorState } from '@/components/ui/feedback'
import { useToast } from '@/components/ui/toast'
import { getBaseline, type Baseline } from '../data/api'
import { getBaselineChoices, getPresets, runSimulation, type BaselineChoices, type Preset, type ScenarioRequest, type Simulation } from './api'
import { initialSettings, prepareScenario } from './settings'
import { ScenarioSettings } from './ScenarioSettings'
import { LivePreview, ScenarioResults } from './ScenarioResults'
import { saveScenario } from '../history/api'
import { useCurrentScenario } from './current-scenario'
import { useStudyLocation } from '../location/LocationContext'
import './simulator.css'

function timeout(controller: AbortController) {
  return AbortSignal.any([controller.signal, AbortSignal.timeout(30000)])
}

export function Simulator() {
  const { place } = useStudyLocation()
  const [settings, setSettings] = useState(initialSettings)
  return <SimulatorForm key={place?.id ?? ''} settings={settings} setSettings={setSettings} />
}

function SimulatorForm({ settings, setSettings }: {
  settings: ReturnType<typeof initialSettings>; setSettings: (settings: ReturnType<typeof initialSettings>) => void
}) {
  const { availability, place } = useStudyLocation()
  const region = availability?.region_id ?? (place?.id === 'lgd-district-545' ? 'mysuru' : place?.id ?? '')
  const [period, setPeriod] = useState('')
  const requestedPeriod = period === 'footprint' ? '' : period
  const [substitute, setSubstitute] = useState('')
  const [acknowledged, setAcknowledged] = useState(false)
  const [choices, setChoices] = useState<BaselineChoices>()
  const [choiceError, setChoiceError] = useState(false)
  const [attempt, setAttempt] = useState(0)
  const legacyDefault = region === 'mysuru' && !period && !substitute
  const alternative = choices?.alternatives.find(option => option.id === substitute)
  const ready = legacyDefault ? !!availability?.simulation_ready
    : !!choices && (substitute ? !!alternative && acknowledged : choices.available.length > 0)
  const [presets, setPresets] = useState<Preset[]>([])
  const [presetsFailed, setPresetsFailed] = useState(false)
  const [baseline, setBaseline] = useState<Baseline | null>(null)
  const [baselineLoading, setBaselineLoading] = useState(false)
  const [run, setRun] = useState<{ request: ScenarioRequest; result: Simulation } | null>(null)
  const [running, setRunning] = useState(false)
  const [saving, setSaving] = useState(false)
  const [savedId, setSavedId] = useState('')
  const [saveError, setSaveError] = useState('')
  const [error, setError] = useState('')
  const [compareOpen, setCompareOpen] = useState(false)
  const activeRun = useRef<AbortController | null>(null)
  const saveId = useRef('')
  const notify = useToast()
  const { setCustom } = useCurrentScenario()

  useEffect(() => () => activeRun.current?.abort(), [])

  useEffect(() => {
    const controller = new AbortController()
    const signal = timeout(controller)
    getPresets(signal).then(options => {
      if (!controller.signal.aborted) setPresets(options)
    }).catch(() => {
      if (!controller.signal.aborted) setPresetsFailed(true)
    })
    return () => controller.abort()
  }, [])

  useEffect(() => {
    if (!region || !legacyDefault) return
    setBaselineLoading(true)
    const controller = new AbortController()
    getBaseline(region, timeout(controller)).then(data => {
      if (!controller.signal.aborted) setBaseline(data)
    }).catch(() => {
      if (!controller.signal.aborted) setBaseline(null)
    }).finally(() => {
      if (!controller.signal.aborted) setBaselineLoading(false)
    })
    return () => controller.abort()
  }, [region, legacyDefault, attempt])

  useEffect(() => {
    if (!region) return
    setChoiceError(false)
    const controller = new AbortController()
    getBaselineChoices(region, requestedPeriod, timeout(controller)).then(data => {
      if (!controller.signal.aborted) setChoices(data)
    }).catch(() => { if (!controller.signal.aborted) setChoiceError(true) })
    return () => controller.abort()
  }, [region, requestedPeriod, attempt])

  useEffect(() => {
    if (run) document.getElementById('sim-results-title')?.focus()
  }, [run])

  useEffect(() => {
    if (compareOpen) document.getElementById('sim-compare-title')?.focus()
  }, [compareOpen])

  const baseRequest = prepareScenario(region, settings)
  const request: ScenarioRequest | string = typeof baseRequest === 'string' || legacyDefault ? baseRequest : {
    ...baseRequest, baseline_options: { ...(requestedPeriod ? { period: requestedPeriod } : {}),
      ...(substitute ? { substitute, acknowledge_substitute: acknowledged } : {}) },
  }
  const regionalPreview = Object.fromEntries(Object.entries({
    ...(acknowledged ? alternative?.indicators : undefined),
    ...choices?.baseline,
  }).map(([key, row]) => [key, { unit: row.unit, value: Number(row.value) }]))
  const previewMessage = !place ? 'Choose a study location to see estimates.'
    : legacyDefault && !baseline ? 'Retry baseline lookup to load the original study estimates.'
    : !legacyDefault && choiceError ? 'Retry baseline lookup to load estimates.'
    : alternative && !acknowledged ? 'Acknowledge the substitute baseline to preview its indicators.'
    : legacyDefault || choices?.available.length || (alternative && acknowledged) ? undefined
    : 'No baseline values are available for this location and period. Choose a different period or a documented substitute.'
  const dirty = !!run && (typeof request === 'string' || JSON.stringify(request) !== JSON.stringify(run.request))

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (activeRun.current || saving || !ready) return
    if (typeof request === 'string') {
      setError(request)
      return
    }

    const controller = new AbortController()
    activeRun.current = controller
    setRunning(true)
    setError('')
    setCompareOpen(false)
    try {
      const result = await runSimulation(request, timeout(controller))
      if (controller.signal.aborted) return
      setSavedId('')
      setSaveError('')
      saveId.current = ''
      setRun({ request, result })
      if (settings.preset === 'custom') setCustom(request)
      notify('Simulation complete')
    } catch (failure) {
      if (controller.signal.aborted) return
      const message = failure instanceof Error ? failure.message : 'An unexpected error occurred.'
      setError(message)
      notify('Simulation could not run')
    } finally {
      if (!controller.signal.aborted) {
        activeRun.current = null
        setRunning(false)
      }
    }
  }

  async function save() {
    if (!run || saving || savedId) return
    setSaving(true)
    setSaveError('')
    try {
      saveId.current ||= crypto.randomUUID()
      const saved = await saveScenario(saveId.current, run.request, run.result)
      setSavedId(saved.id)
      notify('Scenario saved')
    } catch (failure) {
      setSaveError(failure instanceof Error ? failure.message : 'Try saving the scenario again.')
      notify('Could not save scenario')
    } finally {
      setSaving(false)
    }
  }

  function changePeriod(value: string) {
    if ((value === 'footprint' ? '' : value) !== requestedPeriod) setChoices(undefined)
    setPeriod(value)
    setSubstitute('')
    setAcknowledged(false)
    setChoiceError(false)
    setError('')
  }

  function reset() {
    changePeriod('')
    setSettings(initialSettings())
    setRun(null)
    setSaveError('')
    setSavedId('')
    setCustom(null)
    setCompareOpen(false)
    notify('Scenario reset')
  }

  return (
    <div className="simulator">
      <header className="sim-header">
        <div className="sim-header-icon"><FlaskConical size={26} aria-hidden="true" /></div>
        <div>
          <h1>Scenario Simulator</h1>
          <p className="ws-muted">Explore how changes in temperature, rainfall and forest cover affect a regional baseline.</p>
        </div>
      </header>
      {!place && <p className="ws-muted">Choose a study location to start a simulation.</p>}
      {place && <section className="ws-card" aria-label="Simulation baseline settings">
        <h2>Baseline period and coverage</h2>
        <div className="ws-field">
          <label htmlFor="simulation-period">Observation period</label>
          <select id="simulation-period" value={period} disabled={running || saving} onChange={event => changePeriod(event.target.value)}>
            <option value="">{region === 'mysuru' ? 'Original Mysuru study baseline' : 'Recommended period per indicator'}</option>
            {region === 'mysuru' && <option value="footprint">District footprint only · recommended period</option>}
            {[...new Set([...(choices?.periods ?? []), ...(requestedPeriod ? [requestedPeriod] : [])])].map(value =>
              <option key={value} value={value}>{value.replace('/', '–')}</option>)}
          </select>
        </div>
        {legacyDefault && <p className="ws-muted">The original Mysuru study uses station climate normals and a district forest assessment. Choose district footprint only to exclude station readings.</p>}
        {(choiceError || (legacyDefault && !baselineLoading && !baseline && choices)) ? <p role="status">Baseline choices could not load. <button type="button" onClick={() => { setChoiceError(false); setAttempt(value => value + 1) }}>Retry baseline lookup</button></p>
          : !choices ? <p role="status" className="ws-muted">Checking baseline coverage…</p>
          : <>
            {!legacyDefault && choices.missing.length > 0 && <p className="ws-muted">Unavailable at the selected footprint: {choices.missing.map(key => key.replaceAll('_', ' ')).join(', ')}.  {choices.available.length ? 'You can run with the available indicators.' : 'Choose a documented substitute if one is offered.'}</p>}
            {!!choices.alternatives.length && <div className="ws-field">
              <label htmlFor="simulation-substitute">Optional substitute baseline</label>
              <select id="simulation-substitute" value={substitute} disabled={running || saving}
                onChange={event => { setSubstitute(event.target.value); setAcknowledged(false) }}>
                <option value="">Use selected footprint only{legacyDefault ? ' (or keep original Mysuru study)' : ''}</option>
                {choices.alternatives.map(option => <option key={option.id} value={option.id}>
                  {Object.entries(option.indicators).map(([key, record]) => `${key.replaceAll('_', ' ')} · ${record.resolution}`).join(' / ')}
                </option>)}
              </select>
              {alternative && <>
                <ul>{Object.entries(alternative.indicators).map(([key, record]) =>
                  <li key={key} className="ws-muted">{key.replaceAll('_', ' ')} · {record.period} · {record.resolution} <a href={record.source_url} target="_blank" rel="noreferrer">Source</a></li>)}</ul>
                <label><input type="checkbox" checked={acknowledged} disabled={running || saving}
                  onChange={event => setAcknowledged(event.target.checked)} /> I understand these indicators use a different footprint or a point estimate.</label>
              </>}
            </div>}
          </>}
      </section>}
      <div className="sim-layout">
        <div className="sim-left">
          <ScenarioSettings settings={settings} ready={ready} presets={presets}
            presetsFailed={presetsFailed} running={running || saving} onSettings={value => {
              setSettings(value)
              setError('')
            }} onRun={submit} onReset={reset} />
          {error && <ErrorState title="Check your scenario" description={error} />}
        </div>
        <div className="sim-right">
          <LivePreview baseline={legacyDefault ? baseline?.baseline ?? {} : regionalPreview} message={previewMessage} assumptions={settings.assumptions} loading={legacyDefault ? baselineLoading : !!place && !choices && !choiceError} />
          <ScenarioResults result={run?.result ?? null} running={running} dirty={dirty}
            compareOpen={compareOpen} onCompare={() => setCompareOpen(value => !value)}
            saving={saving} onSave={() => void save()} savedLink={savedId ? `/app/history/${savedId}` : undefined} />
          {saveError && <ErrorState title="Could not save scenario" description={saveError} />}
        </div>
      </div>
    </div>
  )
}
