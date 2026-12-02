import { useEffect, useRef, useState } from 'react'
import { Download, Upload } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { EmptyState, ErrorState, LoadingSkeleton } from '@/components/ui/feedback'
import { useToast } from '@/components/ui/toast'
import { PageIntro } from '../WorkspacePages'
import { DatasetDetails } from './DatasetDetails'
import { EnvironmentalObservations } from './EnvironmentalObservations'
import { useStudyLocation } from '../location/LocationContext'
import { exportUrl, getBaseline, importCsv, type Baseline } from './api'
import './data.css'

function message(error: unknown) {
  return error instanceof Error ? error.message : 'Please try again.'
}

export function EnvironmentalData() {
  const { place, availability, failed, retry } = useStudyLocation()
  const region = availability?.baseline_registered ? availability.region_id : ''
  const [data, setData] = useState<Baseline | null>(null)
  const [loadError, setLoadError] = useState('')
  const [importError, setImportError] = useState('')
  const [importing, setImporting] = useState(false)
  const [reload, setReload] = useState(0)
  const fileInput = useRef<HTMLInputElement>(null)
  const upload = useRef<AbortController | null>(null)
  const notify = useToast()

  useEffect(() => () => upload.current?.abort(), [])

  useEffect(() => {
    if (!region) return
    const controller = new AbortController()
    getBaseline(region, AbortSignal.any([controller.signal, AbortSignal.timeout(8000)]))
      .then(result => { if (!controller.signal.aborted) setData(result) })
      .catch(error => { if (!controller.signal.aborted) setLoadError(message(error)) })
    return () => controller.abort()
  }, [region, reload])

  async function handleImport(file?: File) {
    if (!file || upload.current) return
    setImportError('')
    if (!file.name.toLowerCase().endsWith('.csv') || file.size > 1024 * 1024) {
      setImportError('Choose a CSV file of up to 1 MiB.')
      return
    }
    const controller = new AbortController()
    upload.current = controller
    setImporting(true)
    try {
      const result = await importCsv(file, AbortSignal.any([controller.signal, AbortSignal.timeout(15000)]))
      if (controller.signal.aborted) return
      notify(result.changed ? `Saved ${result.changed} CSV record${result.changed === 1 ? '' : 's'}` : 'CSV matches existing records')
      setLoadError('')
      setReload(previous => previous + 1)
      retry()
    } catch (error) {
      if (!controller.signal.aborted) setImportError(message(error))
    } finally {
      if (upload.current === controller) upload.current = null
      if (!controller.signal.aborted) setImporting(false)
    }
  }

  return (
    <>
      <PageIntro title="Environmental Data" description="Review baseline values, observation periods and sources for a study region." />
      {place && <div className="ws-card" style={{ marginBottom: 16 }}><EnvironmentalObservations location={place} /></div>}
      {region && <div className="ws-card data-toolbar">
        <div className="data-actions">
          <input hidden ref={fileInput} type="file" accept=".csv,text/csv" onChange={event => {
            const file = event.currentTarget.files?.[0]
            event.currentTarget.value = ''
            void handleImport(file)
          }} />
          <Button type="button" variant="outline" disabled={!region || importing} onClick={() => fileInput.current?.click()}>
            <Upload size={17} aria-hidden="true" /> {importing ? 'Importing…' : 'Import CSV'}
          </Button>
          {data ? (
            <Button asChild><a href={exportUrl(region)}><Download size={17} aria-hidden="true" /> Export CSV</a></Button>
          ) : (
            <Button type="button" disabled><Download size={17} aria-hidden="true" /> Export CSV</Button>
          )}
        </div>
        <p className="ws-muted data-import-note">Import UTF-8 CSV files matching the export columns. Uploaded observations remain unverified.</p>
      </div>}

      {importError && <ErrorState title="CSV import failed" description={importError} />}
      {loadError ? (
        <ErrorState title="Could not load environmental data" description={loadError}
          action={<Button type="button" variant="outline" onClick={() => {
            setLoadError('')
            setReload(previous => previous + 1)
          }}>Try again</Button>} />
      ) : data ? (
        <DatasetDetails data={data} />
      ) : !place ? (
        <EmptyState title="Choose a study location" description="Use the location picker to explore available observations." />
      ) : (region || (!availability && !failed)) ? (
        <div className="ws-card"><LoadingSkeleton label="Loading environmental data" /></div>
      ) : null}
    </>
  )
}
