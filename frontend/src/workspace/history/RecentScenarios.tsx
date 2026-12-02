import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { History } from 'lucide-react'
import { EmptyState, ErrorState, LoadingSkeleton } from '@/components/ui/feedback'
import { Button } from '@/components/ui/button'
import { formatCreated, listScenarios, type ScenarioSummary } from './api'
import './history.css'

export function RecentScenarios({ regions }: { regions: string[] }) {
  const [items, setItems] = useState<ScenarioSummary[] | null>(null)
  const [error, setError] = useState('')
  const [attempt, setAttempt] = useState(0)

  useEffect(() => {
    const controller = new AbortController()
    Promise.all(regions.map(region => listScenarios({ region, limit: 3 }, controller.signal))).then(results => {
      if (!controller.signal.aborted) setItems(results.flatMap(result => result.items)
        .sort((a, b) => b.created_at.localeCompare(a.created_at)).slice(0, 3))
    }).catch(failure => {
      if (!controller.signal.aborted) setError(failure instanceof Error ? failure.message : 'Try again.')
    })
    return () => controller.abort()
  }, [attempt, regions])

  return (
    <section className="ws-card" aria-labelledby="analytics-recent">
      <h2 id="analytics-recent">Recent scenarios</h2>
      {error ? <ErrorState title="Could not load recent scenarios" description={error}
        action={<Button type="button" variant="outline" onClick={() => { setError(''); setAttempt(value => value + 1) }}>Try again</Button>} /> : items === null ? (
        <LoadingSkeleton label="Loading recent scenarios" />
      ) : !items.length ? (
        <EmptyState title="No saved scenarios for this location" description="Saved simulations will appear here after you save a run." icon={History} />
      ) : (
        <ul className="recent-runs">
          {items.map(row => <li key={row.id}><Link to={`/app/history/${row.id}`}>{row.scenario_name}</Link>
            <p className="ws-muted">{row.region_name} · {row.target_year} · {formatCreated(row.created_at)}</p>
          </li>)}
        </ul>
      )}
      <Link to="/app/history" className="history-text-link">View Simulation History</Link>
    </section>
  )
}
