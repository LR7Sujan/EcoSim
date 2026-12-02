import { useReducedMotion } from 'framer-motion'
import { Bar, BarChart, CartesianGrid, Legend, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { choices, indicators } from './presentation'
import type { ComparisonData } from './api'

export function ComparisonCharts({ data }: { data: ComparisonData }) {
  const reduced = useReducedMotion()
  const showProjected = data.columns.some(column => column.kind !== 'baseline')

  return (
    <div className="cmp-charts">
      {indicators.map(({ id, short }) => {
        const record = data.baseline_snapshot.indicators[id]
        if (!record) return null
        const points = data.columns.map(column => ({
          name: choices.find(choice => choice.id === column.id)?.label ?? column.name,
          baseline: Number(record.value),
          scenario: column.kind === 'baseline' || !column.results[id] ? null : Number(column.results[id].projected_value),
        }))
        return (
          <section className={`ws-card cmp-chart cmp-${id}`} aria-label={`${short} chart`} key={id}>
            <h3>{short} <span>({record.unit})</span></h3>
            <div className="cmp-plot" style={{ height: 115 + points.length * 42 }}>
              <ResponsiveContainer width="100%" height="100%" minWidth={0}>
                <BarChart data={points} layout="vertical" barGap={3} margin={{ top: 10, right: 16, bottom: 4, left: 0 }}>
                  <CartesianGrid horizontal={false} stroke="var(--ws-border)" />
                  <XAxis type="number" domain={id === 'forest_cover' ? [0, 100] : [min => Math.min(0, min), max => Math.max(0, max)]}
                    tick={{ fill: 'var(--ws-muted)', fontSize: 11 }} />
                  <YAxis width={111} type="category" dataKey="name" tickFormatter={name => name.length > 16 ? name.slice(0, 15) + '…' : name} tick={{ fill: 'var(--ws-muted)', fontSize: 11 }} />
                  <Tooltip contentStyle={{ background: 'var(--ws-surface)', borderColor: 'var(--ws-border)' }}
                    itemStyle={{ color: 'var(--ws-text)' }} labelStyle={{ color: 'var(--ws-text)' }}
                    cursor={false} />
                  <Legend iconSize={9} wrapperStyle={{ fontSize: 12 }} formatter={value => <span className="cmp-legend-label">{value}</span>} />
                  <Bar dataKey="baseline" name="Shared baseline" unit={` ${record.unit}`} fill="var(--cmp-baseline)"
                    maxBarSize={14} isAnimationActive={!reduced} animationDuration={320} radius={3} />
                  {showProjected && <Bar dataKey="scenario" name="Scenario value" unit={` ${record.unit}`} fill="var(--cmp-accent)"
                    maxBarSize={14} isAnimationActive={!reduced} animationDuration={320} radius={3} />}
                </BarChart>
              </ResponsiveContainer>
            </div>
          </section>
        )
      })}
    </div>
  )
}
