export const layers = {
  availability: { label: 'Data availability', unit: 'records', stops: [1, 10, 100], colors: ['#b6dbe5', '#5db1c3', '#257b99'], note: 'Count of usable catalog and reviewed baseline records. A location can have observations without enough data to simulate.' },
  forest_cover: { label: 'Forest cover', unit: '%', stops: [0, 20, 40, 60], colors: ['#d4edcc', '#92ca8a', '#4f9b58', '#1a6137'], note: 'ISFR 2021 assessment. Values describe the published state, union territory or district footprint.' },
  temperature: { label: 'Average temperature', unit: '°C', stops: [-100, 15, 25, 30], colors: ['#ffe3a6', '#fcb361', '#ee734b', '#a63b38'], note: '1991–2020 NASA POWER normal at the available grid point. Point estimates do not color an entire district.' },
  annual_rainfall: { label: 'Annual rainfall', unit: 'mm', stops: [0, 500, 1000, 2000], colors: ['#d7ecff', '#9ac9ef', '#4892ce', '#225692'], note: '1991–2020 NASA POWER normal at the available grid point. Point estimates do not color an entire district.' },
  population_density: { label: 'Population density', unit: 'people/km²', stops: [0, 250, 500, 1000], colors: ['#ebe0f5', '#c4a4e1', '#9466bd', '#58357d'], note: 'Census 2011. The map uses matched historical district boundaries for this layer. Select a district to view the published density.' },
  aqi: { label: 'Air quality (AQI)', unit: 'AQI', stops: [0, 51, 101, 201, 301, 401], colors: ['#84c5ad', '#abd083', '#e8cb72', '#eea55f', '#dd6872', '#8d3d62'], note: 'No AQI observations are currently bundled.' },
} as const

export type LayerKey = keyof typeof layers
export type LayerValue = { value: number; unit?: string; period?: string; source_url?: string; spatial_resolution?: string; methodology?: string }
export type MapData = { values: Record<string, LayerValue>; points: (LayerValue & { coordinates: [number, number]; location_id: string })[] }
export const missingColor = '#d0d6dc'

export function colorFor(key: LayerKey, value?: number): string {
  if (value === undefined) return missingColor
  const { stops, colors } = layers[key]
  const index = stops.reduce((matched, start, position) => value >= start ? position : matched, -1)
  return index === -1 ? missingColor : colors[index]
}

export function legendLabel(stops: readonly number[], index: number, unit: string) {
  if (index === stops.length - 1) return `${stops[index]}+ ${unit}`
  if (index === 0 && stops[0] < 0) return `< ${stops[1]} ${unit}`
  return `${stops[index]} to < ${stops[index + 1]} ${unit}`
}
