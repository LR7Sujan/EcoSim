import { useEffect, useId, useRef, useState } from 'react'
import { AnimatePresence, motion, useReducedMotion } from 'framer-motion'
import { ChevronDown, Globe2, MapPin, Star } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { LoadingSkeleton } from '@/components/ui/feedback'
import { geography, india, useStudyLocation, type Place, type PlacePage } from './LocationContext'
import './location.css'

const PAGE = 15

function PlaceOptions({ title, path, search, onSelect }: {
  title: string
  path: string
  search?: boolean
  onSelect: (place: Place) => void
}) {
  const id = useId()
  const suggestions = useRef<HTMLDivElement>(null)
  const [query, setQuery] = useState('')
  const [offset, setOffset] = useState(0)
  const [attempt, setAttempt] = useState(0)
  const [result, setResult] = useState<{ key: string; page?: PlacePage }>()
  const key = JSON.stringify([path, query, offset, attempt])
  const required = search && query.trim().length < 2

  useEffect(() => {
    if (required) return
    const controller = new AbortController()
    const timer = window.setTimeout(() => {
      const params = new URLSearchParams({ limit: String(PAGE), offset: String(offset) })
      if (search) params.set('q', query.trim())
      const separator = path.includes('?') ? '&' : '?'
      geography<PlacePage>(`${path}${separator}${params}`, controller.signal)
        .then(page => { if (!controller.signal.aborted) setResult({ key, page }) })
        .catch(() => { if (!controller.signal.aborted) setResult({ key }) })
    }, search ? 250 : 0)
    return () => { clearTimeout(timer); controller.abort() }
  }, [key, offset, path, query, required, search])

  const current = result?.key === key ? result : undefined
  const page = current?.page
  return (
    <div className="location-options">
      {search && (
        <div className="ws-field">
          <label htmlFor={id}>{title}</label>
          <input id={id} type="search" value={query} maxLength={100} placeholder="Enter at least two characters"
            aria-controls={`${id}-suggestions`} autoComplete="off"
            onKeyDown={event => {
              if (event.key === 'ArrowDown') {
                event.preventDefault()
                suggestions.current?.querySelector<HTMLButtonElement>('li button')?.focus()
              }
            }}
            onChange={event => { setQuery(event.target.value); setOffset(0) }} />
        </div>
      )}
      <div ref={suggestions} id={`${id}-suggestions`} aria-label={title}>
        {required ? <p className="ws-muted">Type to see matching locations.</p>
          : !current ? <LoadingSkeleton label={`Loading ${title.toLowerCase()}`} />
          : !page ? <div role="status">Locations could not load. <Button type="button" variant="outline" onClick={() => setAttempt(n => n + 1)}>Try again</Button></div>
          : !page.items.length ? <p role="status" className="ws-muted">No matching locations.</p>
          : (
            <>
              <p role="status" className="ws-muted">{offset + 1}–{offset + page.items.length} of {page.total}</p>
              <ul className="location-results">
                {page.items.map(place => (
                  <li key={place.id}>
                    <button type="button" onClick={() => onSelect(place)}>
                      <strong>{place.name}</strong>
                      <span>{place.parents.filter(parent => parent.kind !== 'country').map(parent => parent.name).join(' · ') || place.kind.replaceAll('_', ' ')} · {place.id}</span>
                    </button>
                  </li>
                ))}
              </ul>
              {page.total > PAGE && <div className="location-actions">
                <Button type="button" variant="outline" disabled={!offset} onClick={() => setOffset(offset - PAGE)}>Previous</Button>
                <Button type="button" variant="outline" disabled={offset + PAGE >= page.total} onClick={() => setOffset(offset + PAGE)}>Next</Button>
              </div>}
            </>
          )}
      </div>
    </div>
  )
}

export function LocationPicker() {
  const { place, availability, failed, select, favorite, favorites, recent, retry } = useStudyLocation()
  const [open, setOpen] = useState(false)
  const [mode, setMode] = useState<'browse' | 'search'>('browse')
  const [state, setState] = useState<Place>()
  const [district, setDistrict] = useState<Place>()
  const [level, setLevel] = useState<'state' | 'district' | 'city'>('state')
  const [searchStates, setSearchStates] = useState(false)
  const reduce = useReducedMotion()
  const panel = useId()
  const trigger = useRef<HTMLButtonElement>(null)
  const starred = favorites.some(item => item.id === place?.id)
  const parents = place?.parents.filter(item => ['state', 'union_territory', 'district', 'historic_district'].includes(item.kind)) ?? []
  const broad = parents.filter(item => item.kind === 'state' || item.kind === 'union_territory')
  const districts = parents.filter(item => item.kind === 'district')
  const historical = parents.filter(item => item.kind === 'historic_district')
  const labels = [india, ...broad, ...(districts.length ? districts : historical)]
  const crumbs = [...new Set(labels.filter(item => item.id !== place?.id).map(item => item.name))]
  const locations = (items: Place[], title: string) => items.length > 0 && <div>
    <h3>{title}</h3>
    <div className="location-actions">{items.map(item => (
      <Button key={item.id} type="button" variant="outline" onClick={() => choose(item)}>
        {item.name}{item.parents.some(parent => parent.kind === 'district') ? ` · ${item.parents.find(parent => parent.kind === 'district')?.name}` : ''}
      </Button>
    ))}</div>
  </div>

  function choose(next: Place) {
    select(next)
    setOpen(false)
    trigger.current?.focus()
  }

  return (
    <section className="ws-card location-picker" aria-label="Study location" onKeyDown={event => {
      if (event.key === 'Escape' && open) { setOpen(false); trigger.current?.focus() }
    }}>
      <div className="location-heading">
        <div className="location-name">
          <span className="ws-icon"><MapPin size={20} aria-hidden="true" /></span>
          <motion.div key={place?.id ?? 'empty'} initial={{ opacity: 0, y: reduce ? 0 : 4 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: reduce ? 0 : 0.18 }}>
            <p className="location-kicker">Study location</p>
            <strong>{place?.name ?? 'Choose a location'}</strong>
            {place && crumbs.length > 0 && <p className="ws-muted" aria-label="Location breadcrumbs">{crumbs.join(' / ')} / {place.name}</p>}
          </motion.div>
        </div>
        <div className="location-actions">
          {place && <Button type="button" variant="outline" aria-pressed={starred} onClick={() => favorite(place)}><Star size={16} fill={starred ? 'currentColor' : 'none'} /> {starred ? 'Favorited' : 'Favorite'}</Button>}
          {place && <Button type="button" variant="outline" onClick={() => { select(null); setOpen(false) }}>Clear selection</Button>}
          <Button ref={trigger} type="button" aria-expanded={open} aria-controls={panel} onClick={() => setOpen(!open)}>
            {open ? 'Close picker' : 'Browse locations'} <ChevronDown size={16} aria-hidden="true" />
          </Button>
        </div>
      </div>
      {place && <div className="location-status" role="status">
        {failed ? <>Availability could not load. <Button type="button" variant="outline" onClick={retry}>Retry data check</Button></>
          : !availability ? <LoadingSkeleton label="Checking data availability" />
          : availability.simulation_ready ? <>Simulation ready · all three baseline indicators available</>
          : availability.observation_count || availability.baseline_registered
            ? <>Environmental data available · {availability.observation_count} catalog observations · review partial runs and alternatives in Simulator</>
            : <>Environmental baseline unavailable for this location</>}
      </div>}
      <AnimatePresence initial={false}>
        {open && <motion.div id={panel} className="location-panel" initial={{ opacity: 0, y: reduce ? 0 : -5 }}
          animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0 }} transition={{ duration: reduce ? 0 : 0.18 }}>
          <div className="location-actions">
            <Button type="button" variant="outline" onClick={() => choose(india)}><Globe2 size={17} /> India · national level</Button>
            <Button type="button" variant="outline" aria-pressed={mode === 'browse'} onClick={() => setMode('browse')}>Browse by state</Button>
            <Button type="button" variant="outline" aria-pressed={mode === 'search'} onClick={() => setMode('search')}>Nationwide city search</Button>
          </div>
          {mode === 'search' ? <PlaceOptions title="Search cities and towns" path="search?scope=cities" search onSelect={choose} />
            : <>
              <div className="location-actions">
                <Button type="button" variant="outline" aria-pressed={level === 'state'} onClick={() => setLevel('state')}>State or union territory</Button>
                <Button type="button" variant="outline" disabled={!state} aria-pressed={level === 'district'} onClick={() => setLevel('district')}>District</Button>
                <Button type="button" variant="outline" disabled={!district} aria-pressed={level === 'city'} onClick={() => setLevel('city')}>City or town</Button>
              </div>
              {level === 'state' && <>
                <Button type="button" variant="outline" aria-pressed={searchStates} onClick={() => setSearchStates(!searchStates)}>{searchStates ? 'List all states and union territories' : 'Search states and union territories'}</Button>
                <PlaceOptions key={String(searchStates)} title="State or union territory" path={searchStates ? 'search?scope=states' : 'states'} search={searchStates}
                  onSelect={next => { setState(next); setDistrict(undefined); setLevel('district') }} />
              </>}
              {level === 'district' && state && <>
                <Button type="button" onClick={() => choose(state)}>Use {state.name}</Button>
                <PlaceOptions key={state.id} title={`Districts in ${state.name}`} path={`states/${state.id}/districts`}
                  onSelect={next => { setDistrict(next); setLevel('city') }} />
              </>}
              {level === 'city' && district && <>
                <Button type="button" onClick={() => choose(district)}>Use {district.name}</Button>
                <PlaceOptions key={district.id} title={`Cities and towns in ${district.name}`} path={`districts/${district.id}/cities`} onSelect={choose} />
              </>}
            </>}
          {locations(favorites, 'Favorites')}
          {locations(recent, 'Recently selected')}
        </motion.div>}
      </AnimatePresence>
    </section>
  )
}
