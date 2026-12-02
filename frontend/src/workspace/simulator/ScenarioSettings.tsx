import type { FormEvent } from 'react'
import { FlaskConical, LoaderCircle, RotateCcw, SlidersHorizontal } from 'lucide-react'
import { Button } from '@/components/ui/button'
import type { AssumptionKey, Preset } from './api'
import { controls, presetYears, validAdjustment, type Settings } from './settings'

export function ScenarioSettings({ settings, ready, presets, presetsFailed, running, onSettings, onRun, onReset }: {
  settings: Settings
  ready: boolean
  presets: Preset[]
  presetsFailed: boolean
  running: boolean
  onSettings: (value: Settings) => void
  onRun: (event: FormEvent<HTMLFormElement>) => void
  onReset: () => void
}) {
  const currentYear = new Date().getFullYear()

  function changeAssumption(key: AssumptionKey, value: string) {
    onSettings({ ...settings, preset: 'custom', assumptions: { ...settings.assumptions, [key]: value } })
  }

  return (
    <form className="ws-card sim-settings" aria-labelledby="sim-settings-title" onSubmit={onRun} noValidate>
      <h2 id="sim-settings-title"><SlidersHorizontal size={19} aria-hidden="true" /> Scenario settings</h2>
      <fieldset disabled={running} className="sim-fields">
        <legend className="sr-only">Scenario inputs</legend>
        <div className="ws-field">
          <label htmlFor="sim-name">Scenario name</label>
          <input id="sim-name" value={settings.name} placeholder="e.g. Greener future" maxLength={120} required
            onChange={event => onSettings({ ...settings, name: event.target.value })} />
        </div>
        <div className="ws-field">
          <label htmlFor="sim-year">Target year</label>
          <select id="sim-year" value={settings.year} onChange={event => onSettings({ ...settings, year: event.target.value })}>
            {presetYears.map(year => <option value={year} key={year} disabled={Number(year) <= currentYear}>{year}</option>)}
            <option value="custom">Custom future year</option>
          </select>
          {settings.year === 'custom' && (
            <>
              <label htmlFor="sim-custom-year">Custom year</label>
              <input id="sim-custom-year" type="number" min={currentYear + 1} max={9999} step={1} required
                value={settings.customYear} onChange={event => onSettings({ ...settings, customYear: event.target.value })} />
            </>
          )}
          <p className="ws-muted sim-hint">The year labels the scenario. It does not change the calculation.</p>
        </div>

        <fieldset className="sim-presets">
          <legend>Starting assumptions</legend>
          <div className="sim-preset-options">
            {presets.map(preset => (
              <button key={preset.id} type="button" aria-pressed={settings.preset === preset.id}
                onClick={() => onSettings({ ...settings, preset: preset.id, assumptions: { ...preset.assumptions } })}>
                {preset.name}
              </button>
            ))}
            <button type="button" aria-pressed={settings.preset === 'custom'}
              onClick={() => onSettings({ ...settings, preset: 'custom' })}>Custom scenario</button>
          </div>
          <p className="ws-muted sim-hint">{presetsFailed ? 'Presets could not load. You can still edit the changes manually.' : 'Presets are illustrative assumptions for exploring what-if questions.'}</p>
        </fieldset>

        <div className="sim-changes">
          {controls.map(({ key, label, unit, min, max }) => {
            const value = settings.assumptions[key]
            const valid = validAdjustment(key, value)
            const sliderValue = Math.min(max, Math.max(min, Number(value) || 0))
            return (
              <div key={key} className="sim-change">
                <label htmlFor={`slider-${key}`}>{label}</label>
                <label className="sr-only" htmlFor={`number-${key}`}>{label} value</label>
                <div className="sim-adjustment">
                  <input type="range" id={`slider-${key}`} min={min} max={max} step="0.1"
                    value={sliderValue} onChange={event => changeAssumption(key, event.target.value)}
                    aria-valuetext={`${sliderValue} ${unit}`} />
                  <input type="number" id={`number-${key}`} min={min} max={max} step="0.1" required aria-invalid={!valid}
                    value={value} onChange={event => changeAssumption(key, event.target.value)} />
                  <span aria-hidden="true">{unit}</span>
                </div>
                <p className="sim-range"><span>{min} {unit}</span><span>+{max} {unit}</span></p>
              </div>
            )
          })}
          <p className="ws-muted sim-hint">Rainfall and forest cover changes are relative percentages of the baseline.</p>
        </div>
      </fieldset>
      <div className="sim-actions">
        <Button type="submit" disabled={running || !ready}>
          {running ? <LoaderCircle className="sim-spin" size={17} aria-hidden="true" /> : <FlaskConical size={17} aria-hidden="true" />}
          {running ? 'Running simulation…' : 'Run Simulation'}
        </Button>
        <Button type="button" variant="outline" disabled={running} onClick={onReset}><RotateCcw size={16} aria-hidden="true" /> Reset</Button>
      </div>
    </form>
  )
}
