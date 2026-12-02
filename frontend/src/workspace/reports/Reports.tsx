import { useEffect, useRef, useState } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import { Download, FileCode2, FileSpreadsheet, FileText, LoaderCircle } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { EmptyState, ErrorState, LoadingSkeleton } from '@/components/ui/feedback'
import { useToast } from '@/components/ui/toast'
import { indicatorInfo } from '../data/indicators'
import type { Indicator } from '../data/api'
import { periodLabel, qualityLabels } from '../data/observations'
import { formatCreated, getSavedScenario, listScenarios, type SavedScenario, type ScenarioList } from '../history/api'
import { downloadReport, type ReportFormat } from './api'
import { useStudyLocation } from '../location/LocationContext'
import './reports.css'

const PAGE_SIZE = 20
const formats = [
  { id: 'pdf', label: 'PDF', icon: FileText, description: 'Academic report with the methodology, results and recommendations.' },
  { id: 'csv', label: 'CSV', icon: FileSpreadsheet, description: 'One row per indicator, ready to open in a spreadsheet.' },
  { id: 'json', label: 'JSON', icon: FileCode2, description: 'The complete saved simulation and original baseline records.' },
] as const

export function Reports() {
  const { place, availability, failed } = useStudyLocation()
  const region = availability?.region_id
  const [params, setParams] = useSearchParams()
  const [page, setPage] = useState(0)
  const [list, setList] = useState<ScenarioList | null>(null)
  const [listError, setListError] = useState('')
  const [detail, setDetail] = useState<SavedScenario | null>(null)
  const [detailError, setDetailError] = useState<{ id: string; message: string } | null>(null)
  const [retry, setRetry] = useState(0)
  const [busy, setBusy] = useState<ReportFormat | null>(null)
  const [downloadError, setDownloadError] = useState('')
  const activeDownload = useRef<AbortController | null>(null)
  const notify = useToast()
  const id = params.get('scenario')?.trim().toLowerCase() || list?.items[0]?.id || ''
  const selected = detail?.id === id ? detail : null

  useEffect(() => {
    if (place && !region && !failed) return
    const controller = new AbortController()
    listScenarios({ region: region ?? place?.id, limit: PAGE_SIZE, offset: page * PAGE_SIZE }, controller.signal).then(data => {
      if (controller.signal.aborted) return
      if (page && !data.items.length) setPage(Math.max(0, Math.ceil(data.total / PAGE_SIZE) - 1))
      else setList(data)
    }).catch(failure => {
      if (!controller.signal.aborted) setListError(failure instanceof Error ? failure.message : 'Try again.')
    })
    return () => controller.abort()
  }, [page, retry, region, place, failed])

  useEffect(() => {
    if (!id) return
    const controller = new AbortController()
    getSavedScenario(id, controller.signal).then(data => {
      if (!controller.signal.aborted) setDetail(data)
    }).catch(failure => {
      if (!controller.signal.aborted) setDetailError({ id, message: failure instanceof Error ? failure.message : 'Try again.' })
    })
    return () => controller.abort()
  }, [id, retry])

  useEffect(() => () => activeDownload.current?.abort(), [])

  async function download(format: ReportFormat) {
    if (!selected || activeDownload.current) return
    const controller = new AbortController()
    activeDownload.current = controller
    setBusy(format)
    setDownloadError('')
    try {
      await downloadReport(selected.id, format, controller.signal)
      if (!controller.signal.aborted) notify(`${format.toUpperCase()} download started`)
    } catch (failure) {
      if (!controller.signal.aborted) setDownloadError(failure instanceof Error ? failure.message : 'Try the download again.')
    } finally {
      if (!controller.signal.aborted) {
        activeDownload.current = null
        setBusy(null)
      }
    }
  }

  function selectPage(next: number) {
    if (busy) return
    setPage(next)
    setList(null)
    setDetailError(null)
    setDownloadError('')
    setParams({}, { replace: true })
  }

  const run = selected?.simulation
  const outsidePage = !!id && !list?.items.some(item => item.id === id)
  return (
    <div className="scenario-reports">
      <header className="report-header">
        <span className="ws-icon"><FileText size={22} aria-hidden="true" /></span>
        <div><h1>Reports</h1><p className="ws-muted">Export a saved scenario with its original results and sources.</p></div>
      </header>
      {listError ? <ErrorState title="Could not load saved scenarios" description={listError}
        action={<Button type="button" variant="outline" onClick={() => { setListError(''); setRetry(value => value + 1) }}>Try again</Button>} />
        : !list ? <div className="ws-card"><LoadingSkeleton label="Loading saved scenarios" /></div>
        : !list.items.length && !id ? (
          <div className="ws-card"><EmptyState title="No saved scenarios yet" description="Run a simulation and save it to export a report."
            action={<Button asChild><Link to="/app/simulator">Open Scenario Simulator</Link></Button>} /></div>
        ) : (
          <>
            <section className="ws-card report-selection">
              <div className="ws-field">
                <label htmlFor="report-scenario">Saved scenario</label>
                <select id="report-scenario" value={id} disabled={!!busy} onChange={event => {
                  setDetailError(null)
                  setDownloadError('')
                  setParams({ scenario: event.target.value }, { replace: true })
                }}>
                  {outsidePage && <option value={id}>{run?.scenario_name ?? 'Linked saved scenario'}</option>}
                  {list.items.map(item => <option key={item.id} value={item.id}>
                    {item.scenario_name} · {item.region_name} · {item.target_year} · {formatCreated(item.created_at)}
                  </option>)}
                </select>
              </div>
              <Link className="report-link" to="/app/history">View Simulation History</Link>
              {list.total > PAGE_SIZE && <div className="report-pagination">
                <span className="ws-muted">Page {page + 1} of {Math.ceil(list.total / PAGE_SIZE)}</span>
                <Button type="button" variant="outline" disabled={!!busy || page === 0} onClick={() => selectPage(page - 1)}>Previous</Button>
                <Button type="button" variant="outline" disabled={!!busy || (page + 1) * PAGE_SIZE >= list.total} onClick={() => selectPage(page + 1)}>Next</Button>
              </div>}
            </section>
            {detailError?.id === id ? <ErrorState title="Could not open saved scenario" description={detailError.message}
              action={<Button type="button" variant="outline" onClick={() => { setDetailError(null); setRetry(value => value + 1) }}>Try again</Button>} />
              : !run ? <div className="ws-card"><LoadingSkeleton label="Loading report details" /></div> : (
                <>
                  <section className="ws-card report-preview" aria-label="Selected scenario details">
                    <div>
                      <h2>{run.scenario_name}</h2>
                      <p className="ws-muted">{run.baseline_snapshot.region.name} · Target year {run.target_year} · Model {run.model.version}</p>
                    </div>
                    <span className="report-tag">Hypothetical scenario</span>
                    <dl>
                      {(Object.keys(indicatorInfo) as Indicator[]).map(indicator => {
                        const record = run.baseline_snapshot.indicators[indicator]
                        if (!record) return null
                        return <div key={indicator}><dt>{indicatorInfo[indicator].label}</dt>
                          <dd>{periodLabel(record.observation_period)} · {qualityLabels[record.data_quality]}</dd></div>
                      })}
                    </dl>
                  </section>
                  {downloadError && <ErrorState title="Could not download report" description={downloadError} />}
                  <section className="report-formats" aria-label="Report formats" aria-busy={!!busy}>
                    {formats.map(({ id: format, label, description, icon: Icon }) => (
                      <article className="ws-card report-format" key={format}>
                        <span className="ws-icon"><Icon size={20} aria-hidden="true" /></span>
                        <h2>{label}</h2>
                        <p className="ws-muted">{description}</p>
                        <Button type="button" variant={format === 'pdf' ? 'default' : 'outline'} disabled={!!busy}
                          onClick={() => void download(format)}>
                          {busy === format ? <LoaderCircle className="report-spinner" size={16} aria-hidden="true" />
                            : <Download size={16} aria-hidden="true" />}
                          {busy === format ? `Preparing ${label}…` : `Download ${label}`}
                        </Button>
                      </article>
                    ))}
                  </section>
                </>
              )}
          </>
        )}
    </div>
  )
}
