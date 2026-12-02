import { Link } from 'react-router-dom'
import { InsightsPanel } from '../insights/InsightsPanel'
import { ArrowDownUp, Bookmark, ChartColumnIncreasing, FlaskConical } from 'lucide-react'
import { motion, useReducedMotion } from 'framer-motion'
import { Bar, BarChart, CartesianGrid, Cell, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { AnimatedValue } from '@/components/ui/animated-value'
import { Button } from '@/components/ui/button'
import { EmptyState, LoadingSkeleton } from '@/components/ui/feedback'
import { indicatorInfo } from '../data/indicators'
import { periodLabel, qualityLabels } from '../data/observations'
import type { Assumptions, Simulation } from './api'
import { controls, estimateBaseline } from './settings'

const numberFormat = new Intl.NumberFormat('en', { maximumFractionDigits: 4 })
const signedFormat = new Intl.NumberFormat('en', { maximumFractionDigits: 4, signDisplay: 'exceptZero' })

export function LivePreview({ baseline, assumptions, loading, message }: {
  baseline: Parameters<typeof estimateBaseline>[0]
  message?: string
  assumptions: Assumptions
  loading: boolean
}) {
  const values = estimateBaseline(baseline, assumptions)
  return (
    <section className="ws-card sim-preview" aria-labelledby="sim-preview-title">
      <h2 id="sim-preview-title">Live preview</h2>
      <p className="ws-muted">Preliminary estimates update as you edit. Run the simulation to validate your results.</p>
      {loading ? <LoadingSkeleton label="Loading baseline for preview" /> : (
        <dl>
          {controls.map(({ indicator }) => {
            const value = values[indicator]
            return (
              <div key={indicator} className={`sim-${indicator}`}>
                <dt>{indicatorInfo[indicator].label}</dt>
                <dd>{!value ? baseline[indicator] ? 'Check input' : 'Unavailable' : indicator === 'forest_cover' && value.value > 100 ? 'Above 100%' : `${numberFormat.format(value.value)} ${value.unit}`}</dd>
              </div>
            )
          })}
        </dl>
      )}
      {!loading && message && <p className="ws-muted" role="status">{message}</p>}
    </section>
  )
}

function ComparisonCharts({ result }: { result: Simulation }) {
  const reduced = useReducedMotion()
  return (
    <div className="sim-charts">
      {controls.map(({ indicator }) => {
        const record = result.baseline_snapshot.indicators[indicator]
        const outcome = result.results[indicator]
        if (!record || !outcome) return null
        const points = [
          { label: 'Baseline', value: Number(record.value) },
          { label: 'Projected', value: Number(outcome.projected_value) },
        ]
        return (
          <section className={`sim-chart sim-${indicator}`} key={indicator} aria-label={`${indicatorInfo[indicator].label} comparison`}>
            <h3>{indicatorInfo[indicator].label} <span>({outcome.unit})</span></h3>
            <div className="sim-plot">
              <ResponsiveContainer width="100%" height="100%" minWidth={0}>
                <BarChart data={points} margin={{ top: 10, right: 12, left: 0, bottom: 0 }}>
                  <CartesianGrid vertical={false} stroke="var(--ws-border)" />
                  <XAxis dataKey="label" tick={{ fill: 'var(--ws-muted)', fontSize: 12 }} />
                  <YAxis width={46} domain={indicator === 'forest_cover' ? [0, 100] : [min => Math.min(0, min), max => Math.max(0, max)]}
                    tick={{ fill: 'var(--ws-muted)', fontSize: 11 }} />
                  <Tooltip cursor={false} contentStyle={{ background: 'var(--ws-surface)', borderColor: 'var(--ws-border)' }}
                    itemStyle={{ color: 'var(--ws-text)' }} labelStyle={{ color: 'var(--ws-text)' }} />
                  <Bar dataKey="value" name={indicatorInfo[indicator].label} unit={` ${outcome.unit}`}
                    isAnimationActive={!reduced} animationDuration={320} radius={3} maxBarSize={56}>
                    <Cell fill="var(--sim-baseline-bar)" /><Cell fill="var(--sim-accent)" />
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
            </div>
          </section>
        )
      })}
    </div>
  )
}

export function ScenarioResults({ result, running, dirty, compareOpen, onCompare, onSave, saving, savedLink, comparisonHref = "/app/comparison" }: {
  result: Simulation | null
  running: boolean
  dirty: boolean
  compareOpen: boolean
  onCompare: () => void
  onSave?: () => void
  saving?: boolean
  savedLink?: string
  comparisonHref?: string
}) {
  const reduced = useReducedMotion()
  return (
    <section className="ws-card sim-results" aria-labelledby="sim-results-title" aria-busy={running}>
      <h2 id="sim-results-title" tabIndex={-1}>Simulation results</h2>
      {running ? <LoadingSkeleton label="Running simulation" /> : !result ? (
        <EmptyState title="Ready when you are" description="Name your scenario, adjust the settings, then run it to compare the baseline and projected values." icon={FlaskConical} />
      ) : (
        <motion.div className="sim-result-body" initial={reduced ? false : { opacity: 0, y: 8 }}
          animate={{ opacity: 1, y: 0 }} transition={{ duration: reduced ? 0 : 0.35 }}>
          <div className="sim-result-intro">
            <div>
              <p className="sim-result-name">{result.scenario_name} · {result.target_year}</p>
              <p className="ws-muted">{result.baseline_snapshot.region.name} · {result.model.interpretation}</p>
            </div>
            <span className="sim-status">API validated</span>
          </div>
          {dirty && <p className="sim-stale" role="status">Settings changed. Run again to update the results below.</p>}

          {result.baseline_snapshot.selection?.substitute && <p className="ws-muted">This run uses an acknowledged substitute. The source footprint is listed with each result.</p>}
          <div className="sim-result-metrics">
            {controls.map(({ indicator }) => {
              const record = result.baseline_snapshot.indicators[indicator]
              const outcome = result.results[indicator]
              const { label, icon: Icon } = indicatorInfo[indicator]
              if (!record || !outcome) return <article className="sim-result-metric" key={indicator}>
                <h3>{label}</h3><p className="ws-muted">Unavailable for this run</p>
              </article>
              const isProxy = indicator === 'temperature' && record.data_quality === 'derived'
              const change = Number(outcome.absolute_change)
              const relative = outcome.relative_change_percent
              return (
                <article className={`sim-result-metric sim-${indicator}`} key={indicator}>
                  <h3><Icon size={17} aria-hidden="true" /> {isProxy ? `${label} proxy` : label}</h3>
                  <dl>
                    <div><dt>Baseline</dt><dd>{numberFormat.format(Number(record.value))} {record.unit}</dd></div>
                    <div><dt>Projected</dt><dd><AnimatedValue value={Number(outcome.projected_value)} unit={outcome.unit} /></dd></div>
                  </dl>
                  <p className="sim-delta">
                    {change === 0 ? 'No change' : `${signedFormat.format(change)} ${outcome.absolute_unit}`}
                    {indicator !== 'temperature' && relative !== null ? ` · ${signedFormat.format(Number(relative))}% relative` : ''}
                  </p>
                  <p className="ws-muted sim-hint">{[record.scope, periodLabel(record.observation_period), qualityLabels[record.data_quality]].filter(Boolean).join(' · ')}</p>
                  <p className="ws-muted sim-hint">Source: {record.source}{record.notes ? `. ${record.notes}` : ''}</p>
                </article>
              )
            })}
          </div>
          <p className="ws-muted sim-hint">For forest cover, percentage points show the change in share of land. Relative percent compares that change with the starting share.</p>
          <div className="sim-result-actions">
            <Button asChild variant="outline"><Link to={comparisonHref}>Open Scenario Comparison</Link></Button>
            <Button type="button" variant="outline" aria-expanded={compareOpen} aria-controls="sim-comparison" onClick={onCompare}>
              <ArrowDownUp size={16} aria-hidden="true" /> {compareOpen ? 'Hide Comparison' : 'Compare Results'}
            </Button>
            {savedLink ? (
              <Button asChild variant="outline"><Link to={savedLink}>Open Saved Scenario</Link></Button>
            ) : onSave && (
              <Button type="button" variant="outline" disabled={saving} onClick={onSave}>
                <Bookmark size={16} aria-hidden="true" /> {saving ? 'Saving…' : 'Save Scenario'}
              </Button>
            )}
          </div>
          <section id="sim-comparison" className="sim-comparison" hidden={!compareOpen}>
            {compareOpen && <>
              <h3 id="sim-compare-title" tabIndex={-1}><ChartColumnIncreasing size={19} aria-hidden="true" /> Baseline vs. projected</h3>
              <p className="ws-muted">Each chart uses its own unit. The figures above show the size of each change.</p>
              <ComparisonCharts result={result} />
            </>}
          </section>
          <InsightsPanel insights={result.insights} />
          <details className="sim-limitations">
            <summary>Model limitations</summary>
            <p>{result.model.target_year_role}</p>
            <ul>{result.model.limitations.map(text => <li key={text}>{text}</li>)}</ul>
          </details>
        </motion.div>
      )}
    </section>
  )
}
