import { useId, useState } from 'react'
import { InsightsPanel } from '../insights/InsightsPanel'
import type { ComparisonColumn } from './api'

export function ComparisonInsights({ columns }: { columns: ComparisonColumn[] }) {
  const selectId = useId()
  const [active, setActive] = useState('')
  const column = columns.find(item => item.id === active) ?? columns.find(item => item.kind !== 'baseline') ?? columns[0]
  if (!column) return null

  return (
    <div className="ws-card">
      <div className="ws-field eco-comparison-choice">
        <label htmlFor={selectId}>Scenario to interpret</label>
        <select id={selectId} value={column.id} onChange={event => setActive(event.target.value)}>
          {columns.map(item => <option value={item.id} key={item.id}>{item.name}</option>)}
        </select>
      </div>
      <InsightsPanel insights={column.insights} key={column.id} />
    </div>
  )
}
