import { useEffect, useRef } from 'react'
import { circleMarker, geoJSON, latLngBounds, map as leafletMap, type Map as LeafletMap } from 'leaflet'
import type { FeatureCollection, Geometry } from 'geojson'
import { useReducedMotion } from 'framer-motion'
import { colorFor, type LayerKey, type MapData } from './layers'
import 'leaflet/dist/leaflet.css'

export type MapProps = { id: string; name: string }
export type Shapes = FeatureCollection<Geometry, MapProps>
const indiaBounds = latLngBounds([6.5, 67.5], [36.5, 98])

function label(text: string) {
  const node = document.createElement('span')
  node.textContent = text
  return node
}

export function MapCanvas({ states, districts, historical, cities, activeState, selected, layer, data, reset, choose, choosePoint }: {
  states: Shapes
  districts?: Shapes
  historical?: Shapes
  cities?: Shapes
  activeState: string
  selected?: string
  layer: LayerKey
  data?: MapData
  reset: number
  choose: (feature: MapProps) => void
  choosePoint: (point: NonNullable<MapData['points'][number]>) => void
}) {
  const element = useRef<HTMLDivElement>(null)
  const map = useRef<LeafletMap | null>(null)
  const reduce = useReducedMotion()
  const actions = useRef({ choose, choosePoint })
  useEffect(() => { actions.current = { choose, choosePoint } }, [choose, choosePoint])

  useEffect(() => {
    if (!element.current) return
    const instance = leafletMap(element.current, { zoomControl: true, attributionControl: false,
      minZoom: 3, maxZoom: 13, scrollWheelZoom: false, zoomSnap: 0.25 })
    map.current = instance
    instance.fitBounds(indiaBounds, { padding: [10, 10], animate: false })
    const observer = new ResizeObserver(() => instance.invalidateSize({ pan: false }))
    observer.observe(element.current)
    return () => { observer.disconnect(); instance.remove(); map.current = null }
  }, [])

  useEffect(() => {
    const instance = map.current
    if (!instance) return
    function add(collection: Shapes) {
      return geoJSON(collection, {
        style: feature => {
          const id = feature?.properties.id ?? ''
          return { className: `india-boundary boundary-${id}`, color: id === selected ? '#144b58' : '#687b80', weight: id === selected ? 2.5 : 0.8,
            fillOpacity: 0.91, fillColor: colorFor(layer, data?.values[id]?.value) }
        },
        onEachFeature: (feature, polygon) => {
          const value = data?.values[feature.properties.id]
          const summary = value ? `${value.value.toLocaleString(undefined, { maximumFractionDigits: 2 })} ${value.unit ?? 'records'}${value.period ? ` · ${value.period}` : ''}` : 'No mapped observation'
          polygon.bindTooltip(label(`${feature.properties.name} · ${summary}`), { sticky: true })
          polygon.on('click', () => actions.current.choose(feature.properties))
        },
      }).addTo(instance!)
    }
    const stateShapes = activeState && districts?.features.length
      ? { ...states, features: states.features.filter(feature => feature.properties.id !== activeState) }
      : states
    const stateLayer = add(historical?.features.length ? historical : stateShapes)
    const districtLayer = !historical && districts ? add(districts) : undefined
    const pointLayer = geoJSON(undefined, {
      pointToLayer: (feature, coordinate) => circleMarker(coordinate, { className: `india-city-point city-${feature.properties.id}`, radius: 4, color: '#fff', weight: 1,
        fillColor: '#254f60', fillOpacity: 1 }).bindTooltip(label(feature.properties.name))
        .on('click', () => actions.current.choose(feature.properties)),
    }).addTo(instance)
    const climateLayer = (data?.points ?? []).map(point => circleMarker([point.coordinates[1], point.coordinates[0]], {
      className: 'india-climate-point', radius: 8, color: '#203742', weight: 2, fillOpacity: 1, fillColor: colorFor(layer, point.value),
    }).bindTooltip(label(`Bengaluru grid point · ${point.value.toFixed(1)} ${point.unit}`))
      .on('click', () => actions.current.choosePoint(point)).addTo(instance))
    const refreshCities = () => {
      pointLayer.clearLayers()
      if (!cities || instance.getZoom() < 6) return
      const bounds = instance.getBounds()
      const visible: Shapes = { ...cities, features: cities.features.filter(feature => {
        if (feature.geometry.type !== 'Point') return false
        const [lon, lat] = feature.geometry.coordinates
        return bounds.contains([lat, lon])
      }).slice(0, 48) }
      pointLayer.addData(visible)
    }
    refreshCities()
    instance.on('moveend', refreshCities)
    return () => {
      instance.off('moveend', refreshCities)
      stateLayer.remove()
      districtLayer?.remove()
      pointLayer.remove()
      climateLayer.forEach(marker => marker.remove())
    }
  }, [states, districts, historical, cities, activeState, selected, layer, data])

  useEffect(() => {
    const instance = map.current
    if (!instance) return
    const district = (historical ?? districts)?.features.find(feature => feature.properties.id === selected)
    const city = cities?.features.find(feature => feature.properties.id === selected)
    const state = states.features.find(feature => feature.properties.id === activeState)
    if (city?.geometry.type === 'Point') {
      const [lon, lat] = city.geometry.coordinates
      instance.setView([lat, lon], 8, { animate: !reduce })
      return
    }
    const shape = district ?? state
    const bounds = shape ? geoJSON(shape).getBounds() : indiaBounds
    instance.fitBounds(bounds, { padding: [24, 24], maxZoom: 10, animate: !reduce, duration: 0.35 })
  }, [activeState, districts, historical, cities, reduce, reset, selected, states])

  return <div ref={element} className="india-map-canvas" aria-label="Interactive India boundary map" />
}
