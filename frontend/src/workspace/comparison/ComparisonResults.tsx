import { AnimatePresence, motion, useReducedMotion } from 'framer-motion'
import { Link } from 'react-router-dom'
import { periodLabel, qualityLabels } from '../data/observations'
import { ComparisonCharts } from './ComparisonCharts'
import { ComparisonInsights } from './ComparisonInsights'
import { formatValue, indicators } from './presentation'
import type { ComparisonData } from './api'

function ComparisonSummary({ data }: { data: ComparisonData }) {
  const scenarios = data.columns.filter(column => column.kind !== 'baseline')
  return (
    <section className="ws-card cmp-summary" aria-labelledby="cmp-summary-title">
      <h2 id="cmp-summary-title">What the comparison shows</h2>
      {scenarios.length === 0 ? <p className="ws-muted">Select a preset or custom scenario to see how its assumptions change the baseline.</p> : (
        <ul className="cmp-summary-list">
          {indicators.map(({ id, short }) => {
            const record = data.baseline_snapshot.indicators[id]
            const values = scenarios.flatMap(column => {
              const outcome = column.results[id]
              return outcome ? [Number(outcome.projected_value)] : []
            })
            if (!record || !values.length) return null
            const min = Math.min(...values)
            const max = Math.max(...values)
            return (
              <li key={id}>
                <strong>{short}:</strong> {min === max
                  ? `The selected scenario values are ${formatValue(min)} ${record.unit}, compared with a baseline of ${formatValue(record.value)} ${record.unit}.`
                  : `The selected scenarios range from ${formatValue(min)} to ${formatValue(max)} ${record.unit}, compared with a baseline of ${formatValue(record.value)} ${record.unit}.`}
              </li>
            )
          })}
        </ul>
      )}
      <p className="ws-muted">Differences are measured against the shared baseline. A relative change is unavailable when the baseline is zero. Relative changes in Celsius are arithmetic only.</p>
    </section>
  )
}

export function ComparisonResults({ data }: { data: ComparisonData }) {
  const reduced = useReducedMotion()
  const { region, indicators: snapshot } = data.baseline_snapshot
  const periods = new Set(Object.values(snapshot).map(record => record.observation_period))
  return (
    <>
      <section className="ws-card cmp-provenance" aria-labelledby="cmp-provenance-title">
        <div>
          <h2 id="cmp-provenance-title">Shared baseline · {region.name}</h2>
          <p className="ws-muted">{periods.size > 1 ? 'The indicators use different observation periods. Each scenario uses the same period and source for a given indicator.' : 'Every scenario uses the same baseline records.'}</p>
        </div>
        <dl>
          {indicators.map(({ id, short }) => {
            const record = snapshot[id]
            if (!record) return <div key={id}><dt>{short}</dt><dd>Unavailable</dd></div>
            return <div key={id}><dt>{short}</dt><dd>{periodLabel(record.observation_period)} · {qualityLabels[record.data_quality]}</dd><dd>{record.scope || record.source}</dd></div>
          })}
        </dl>
        {data.columns.some(column => column.kind === 'saved')
          ? <p className="ws-muted">Saved scenarios and any selected presets use this original saved baseline snapshot.</p>
          : <Link to="/app/data">View baseline sources</Link>}
      </section>

      {!!data.columns.length && <>
        <section aria-label="Scenario metric cards" className="cmp-cards">
          <AnimatePresence initial={false}>
            {data.columns.map(column => (
              <motion.article key={column.id} layout={reduced ? false : 'position'} className="ws-card cmp-card"
                initial={reduced ? false : { opacity: 0, y: 7 }} animate={{ opacity: 1, y: 0 }}
                exit={{ opacity: 0 }} transition={{ duration: reduced ? 0 : 0.24 }}>
                <h3>{column.name}</h3>
                <p className="ws-muted">{column.kind === 'baseline' ? 'Source records' : column.kind === 'preset' ? 'Hypothetical preset' : `${column.kind === 'saved' ? 'Saved scenario' : 'Current custom'} · ${column.target_year}`}</p>
                <dl>
                  {indicators.map(({ id, short }) => (
                    <div key={id} className={`cmp-${id}`}>
                      <dt>{short}</dt>
                      <dd>{column.results[id] ? `${formatValue(column.results[id].projected_value)} ${column.results[id].unit}` : 'Unavailable'}</dd>
                    </div>
                  ))}
                </dl>
              </motion.article>
            ))}
          </AnimatePresence>
        </section>

        <ComparisonSummary data={data} />
        <ComparisonCharts data={data} />
        <ComparisonInsights columns={data.columns} />

        <section className="ws-card cmp-table-card" aria-labelledby="cmp-table-title">
          <h2 id="cmp-table-title">Comparison table</h2>
          <p className="ws-muted">Forest-cover differences are shown in percentage points and relative percent.</p>
          <div className="cmp-table-scroll" tabIndex={0} role="region" aria-label="Scrollable comparison table">
            <table className="cmp-table" aria-labelledby="cmp-table-title">
              <thead><tr>
                <th scope="col">Scenario</th><th scope="col">Indicator</th><th scope="col">Baseline</th><th scope="col">Scenario value</th>
                <th scope="col">Absolute difference</th><th scope="col">Relative difference</th><th scope="col">Baseline period</th>
              </tr></thead>
              <tbody>
                {data.columns.flatMap(column => indicators.map(({ id, short }) => {
                  const record = snapshot[id]
                  const result = column.results[id]
                  if (!record || !result) return null
                  return (
                    <tr key={`${column.id}-${id}`}>
                      <th scope="row">{column.name}</th><td>{short}</td><td>{formatValue(record.value)} {record.unit}</td>
                      <td>{formatValue(result.projected_value)} {result.unit}</td>
                      <td>{formatValue(result.absolute_change, true)} {result.absolute_unit}</td>
                      <td>{result.relative_change_percent === null ? 'Unavailable' : `${formatValue(result.relative_change_percent, true)}%`}</td>
                      <td>{periodLabel(record.observation_period)}</td>
                    </tr>
                  )
                }))}
              </tbody>
            </table>
          </div>
        </section>
      </>}
    </>
  )
}
