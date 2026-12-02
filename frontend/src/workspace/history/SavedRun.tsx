import { useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { Button } from '@/components/ui/button'
import { ErrorState, LoadingSkeleton } from '@/components/ui/feedback'
import { ScenarioResults } from '../simulator/ScenarioResults'
import { comparisonLink, formatCreated, getSavedScenario, type SavedScenario } from './api'
import '../simulator/simulator.css'
import './history.css'

export function SavedRun() {
  const { scenarioId } = useParams()
  const [data, setData] = useState<SavedScenario | null>(null)
  const [error, setError] = useState('')
  const [expanded, setExpanded] = useState(false)

  useEffect(() => {
    if (!scenarioId) return
    const controller = new AbortController()
    getSavedScenario(scenarioId, controller.signal).then(value => {
      if (!controller.signal.aborted) setData(value)
    }).catch(failure => {
      if (!controller.signal.aborted) setError(failure instanceof Error ? failure.message : 'Try again.')
    })
    return () => controller.abort()
  }, [scenarioId])

  return (
    <div className="scenario-history simulator">
      <header className="history-header history-selection">
        <div><h1>Saved Scenario</h1>
          <p className="ws-muted">{data ? `Saved ${formatCreated(data.created_at)} · Model ${data.simulation.model.version}` : 'Review a saved simulation and its original baseline.'}</p>
        </div>
        <div className="history-row-actions">
          {data && <Button asChild><Link to={`/app/reports?scenario=${data.id}`}>Export report</Link></Button>}
          <Button asChild variant="outline"><Link to="/app/history">Back to history</Link></Button>
        </div>
      </header>
      {error ? <ErrorState title="Could not open saved scenario" description={error} /> : data ? (
        <ScenarioResults result={data.simulation} running={false} dirty={false}
          compareOpen={expanded} onCompare={() => setExpanded(value => !value)}
          comparisonHref={comparisonLink(data.simulation.baseline_snapshot.region.id, [data.id])} />
      ) : <div className="ws-card"><LoadingSkeleton label="Loading saved scenario" /></div>}
    </div>
  )
}
