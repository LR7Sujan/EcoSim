import { useEffect, useRef, useState } from 'react'
import { Link } from 'react-router-dom'
import { motion, useReducedMotion } from 'framer-motion'
import { Button } from '@/components/ui/button'
import { LoadingSkeleton } from '@/components/ui/feedback'
import { apiBaseUrl } from '@/lib/api'
import { geography, india, useStudyLocation, type Place } from '../location/LocationContext'
import { MapCanvas, type MapProps, type Shapes } from './MapCanvas'
import { layers, legendLabel, missingColor, type LayerKey, type LayerValue, type MapData } from './layers'
import './map.css'

const shapeCache = new Map<string, Shapes>()
const mappings = Object.entries(layers) as [LayerKey, typeof layers[LayerKey]][]

function useShapes(name: string) {
  const [result, setResult] = useState<{ name: string; failed?: boolean }>()
  useEffect(() => {
    if (!name || shapeCache.has(name)) return
    const controller = new AbortController()
    fetch(`${import.meta.env.BASE_URL}maps/${name}.json`, { signal: controller.signal })
      .then(response => {
        if (!response.ok) throw new Error('Boundary file unavailable')
        return response.json() as Promise<Shapes>
      })
      .then(data => { if (!controller.signal.aborted) { shapeCache.set(name, data); setResult({ name }) } })
      .catch(() => { if (!controller.signal.aborted) setResult({ name, failed: true }) })
    return () => controller.abort()
  }, [name])
  return { value: shapeCache.get(name), failed: result?.name === name && !!result.failed }
}

export default function IndiaMap({ preview = false }: { preview?: boolean }) {
  const { place, select } = useStudyLocation()
  const [layer, setLayer] = useState<LayerKey>('forest_cover')
  const [data, setData] = useState<{ layer: LayerKey; value?: MapData }>()
  const [reset, setReset] = useState(0)
  const [issue, setIssue] = useState('')
  const [point, setPoint] = useState<{ layer: LayerKey; value: LayerValue }>()
  const pending = useRef<AbortController | null>(null)
  const reduce = useReducedMotion()
  const state = place?.id.startsWith('lgd-state-') ? place
    : place?.parents.find(parent => parent.id.startsWith('lgd-state-'))
  const stateId = state?.id ?? ''
  const states = useShapes('states')
  const districts = useShapes(layer === 'population_density' ? '' : stateId)
  const historical = useShapes(layer === 'population_density' ? 'census-2011' : '')
  const cities = useShapes(stateId ? 'cities' : '')
  const active = data?.layer === layer ? data : undefined
  const observation = point?.layer === layer && place?.id === 'lgd-district-525' ? point.value : undefined
  const value = observation ?? active?.value?.values[place?.id ?? 'india']
  const config = layers[layer]

  useEffect(() => {
    const controller = new AbortController()
    fetch(`${apiBaseUrl}/api/environment/map?indicator=${layer}`, {
      signal: AbortSignal.any([controller.signal, AbortSignal.timeout(10000)]),
    })
      .then(response => {
        if (!response.ok) throw new Error('Indicator data unavailable')
        return response.json() as Promise<MapData>
      })
      .then(value => { if (!controller.signal.aborted) setData({ layer, value }) })
      .catch(() => { if (!controller.signal.aborted) setData({ layer }) })
    return () => controller.abort()
  }, [layer, reset])

  useEffect(() => () => pending.current?.abort(), [])

  function choose(feature: MapProps, nextPoint?: LayerValue) {
    setIssue('')
    pending.current?.abort()
    const controller = new AbortController()
    pending.current = controller
    const stateShape = states.value?.features.some(shape => shape.properties.id === feature.id)
    const districtShape = districts.value?.features.some(shape => shape.properties.id === feature.id)
    const fallback: Place = { ...feature, kind: stateShape ? 'state' : districtShape ? 'district' : feature.id.startsWith('census-district-') ? 'historic_district' : 'town',
      parents: stateShape ? [india] : state ? [india, state] : [india] }
    geography<Place & { ancestors: Place['parents'] }>(`locations/${feature.id}`, controller.signal)
      .then(result => {
        if (!controller.signal.aborted) {
          select({ id: result.id, name: result.name, kind: result.kind, parents: result.ancestors })
          setPoint(nextPoint ? { layer, value: nextPoint } : undefined)
        }
      }).catch(() => {
        if (!controller.signal.aborted) {
          select(fallback)
          setPoint(undefined)
          setIssue('Showing the bundled boundary or marker. The live location catalog is unavailable.')
        }
      })
  }

  return (
    <section className={preview ? "india-map-page nation-map-preview" : "india-map-page"} aria-labelledby="india-map-heading">
      <header>
        {preview ? <h3 id="india-map-heading">India Environmental Map</h3> : <h1 id="india-map-heading">India Environmental Map</h1>}
        <p className="ws-muted">Select a region on the map or use the shared location search. Select a state to explore its districts.</p>
      </header>
      <div className="ws-card india-map-panel">
        <div className="india-map-controls">
          <div className="ws-field">
            <label htmlFor="india-map-layer">Environmental layer</label>
            <select id="india-map-layer" value={layer} onChange={event => { setPoint(undefined); setLayer(event.target.value as LayerKey) }}>
              {mappings.map(([key, item]) => <option value={key} key={key}>{item.label}</option>)}
            </select>
          </div>
          <Button type="button" variant="outline" onClick={() => {
            pending.current?.abort(); select(india); setPoint(undefined); setIssue(''); setReset(previous => previous + 1)
          }}>Reset map view</Button>
        </div>
        {states.value ? <MapCanvas states={states.value} districts={districts.value} historical={historical.value} cities={cities.value} activeState={stateId}
          selected={place?.id} layer={layer} data={active?.value} reset={reset} choose={choose}
          choosePoint={item => choose({ id: item.location_id, name: 'Bengaluru Urban' }, item)} />
          : states.failed ? <p role="status">Local boundary files could not be loaded.</p>
          : <LoadingSkeleton label="Loading India boundaries" />}
        {layer === 'population_density' && !historical.value && <p className="ws-muted" role="status">{historical.failed ? 'Census 2011 boundaries are unavailable.' : 'Loading Census 2011 boundaries…'}</p>}
        {layer !== 'population_density' && stateId && !districts.value && <p className="ws-muted" role="status">{districts.failed ? 'District boundaries are unavailable for this state.' : 'Loading district boundaries…'}</p>}
        {!active ? <p role="status" className="ws-muted">Loading environmental layer…</p>
          : !active.value && <p role="status">Live environmental values are unavailable. Local boundaries remain visible.</p>}
        {issue && <p role="status">{issue}</p>}
        <div className="india-map-legend" aria-label="Map legend">
          {config.colors.map((color, index) => <span key={color}><i style={{ backgroundColor: color }} />{legendLabel(config.stops, index, config.unit)}</span>)}
          <span><i style={{ backgroundColor: missingColor }} />No mapped observation</span>
        </div>
        <p className="ws-muted">{config.note}</p>
        <p className="ws-muted india-map-credit">Boundaries: <a href="https://lgdirectory.gov.in/">LGD</a> / BharatMaps via <a href="https://github.com/ramSeraph/indian_admin_boundaries/releases">Indian Administrative Boundaries</a> and <a href="https://datameet.org/">DataMeet</a> · Census 2011 districts: <a href="https://github.com/datameet/maps/tree/master/Districts">DataMeet (CC BY 2.5 India)</a> · City points: <a href="https://www.naturalearthdata.com/downloads/10m-cultural-vectors/10m-populated-places/">Natural Earth</a></p>
      </div>
      <motion.aside key={`${place?.id}-${layer}-${!!observation}`} className="ws-card india-map-information"
        aria-label="Environmental information" aria-live="polite"
        initial={{ opacity: reduce ? 1 : 0, y: reduce ? 0 : 5 }} animate={{ opacity: 1, y: 0 }}>
        <h2>{observation ? 'Bengaluru climate grid point' : place?.name ?? 'India'}</h2>
        <p>{config.label}: <strong>{value ? new Intl.NumberFormat(undefined, { maximumFractionDigits: 2 }).format(value.value) + ' ' + (value.unit ?? config.unit) : 'No mapped observation'}</strong></p>
        {value?.period && <p className="ws-muted">{value.period} · {value.spatial_resolution}</p>}
        {value?.methodology && <p className="ws-muted">{value.methodology}</p>}
        {value?.source_url && <a href={value.source_url} target="_blank" rel="noreferrer">Observation source</a>}
        {layer === 'availability' && value && <p className="ws-muted">Source dates and units are listed in Environmental Data.</p>}
        {preview ? <Link to="/app/map">Open full environmental map</Link> : <Link to="/app/data">Explore environmental records</Link>}
      </motion.aside>
    </section>
  )
}
