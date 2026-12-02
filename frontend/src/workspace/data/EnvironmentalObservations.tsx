import { useEffect, useState } from 'react'
import { Button } from '@/components/ui/button'
import { apiBaseUrl } from '@/lib/api'

type Observation = {
  series: string
  statistic: string
  indicator: string
  period: string
  value: number | null
  unit: string
  source_url: string
  spatial_resolution: string
  quality: string
  methodology: string
}
type Page = { total: number; items: Observation[] }

const pageSize = 10
const indicatorNames: Record<string, string> = {
  temperature: 'Mean temperature',
  pm25: 'PM2.5',
  pm10: 'PM10',
  aqi: 'AQI',
}

export function EnvironmentalObservations({ location }: { location: { id: string; name: string } }) {
  const [offset, setOffset] = useState(0)
  const [page, setPage] = useState<Page>()
  const [error, setError] = useState(false)

  useEffect(() => {
    const controller = new AbortController()
    fetch(`${apiBaseUrl}/api/environment/locations/${encodeURIComponent(location.id)}/observations?limit=${pageSize}&offset=${offset}`, { signal: controller.signal })
      .then(response => {
        if (!response.ok) throw new Error('Environmental observations unavailable')
        return response.json() as Promise<Page>
      })
      .then(setPage)
      .catch(() => { if (!controller.signal.aborted) setError(true) })
    return () => controller.abort()
  }, [location.id, offset])

  function goTo(next: number) {
    setPage(undefined)
    setError(false)
    setOffset(next)
  }

  return (
    <section className="environment-observations" aria-label={`Environmental observations for ${location.name}`}>
      <h3>Environmental observations · {location.name}</h3>
      <p className="ws-muted">Published assessments and climate series are shown at their source resolution.</p>
      {error ? <p role="status">Environmental observations could not be loaded.</p>
        : !page ? <p role="status">Loading environmental observations…</p>
        : page.total === 0 ? <p role="status">No environmental observations have been imported for this location.</p>
        : (
          <>
            <ul>
              {page.items.map(row => (
                <li key={`${row.indicator}-${row.period}-${row.statistic}-${row.series}`}>
                  <strong>{indicatorNames[row.indicator] ?? row.indicator.replaceAll('_', ' ')}</strong>
                  {' · '}{row.period}{' · '}{row.value === null ? 'Unavailable' : `${new Intl.NumberFormat(undefined, { maximumFractionDigits: 3 }).format(row.value)} ${row.unit}`}
                  <p className="ws-muted">{row.quality.replaceAll('_', ' ')} · {row.spatial_resolution}</p>
                  <p className="ws-muted">{row.methodology} <a href={row.source_url} target="_blank" rel="noreferrer">Source</a></p>
                </li>
              ))}
            </ul>
            {page.total > pageSize && (
              <div className="geography-pagination">
                <Button type="button" variant="outline" disabled={offset === 0} onClick={() => goTo(offset - pageSize)}>Previous observations</Button>
                <Button type="button" variant="outline" disabled={offset + pageSize >= page.total} onClick={() => goTo(offset + pageSize)}>Next observations</Button>
              </div>
            )}
          </>
        )}
    </section>
  )
}
