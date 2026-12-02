import { CloudRain, Flame, Layers3, Leaf, SlidersHorizontal, Thermometer, Trees } from 'lucide-react'

export const indicators = [
  { name: 'Temperature', icon: Thermometer, tone: 'warm', description: 'Explore how changes in average temperature can affect local conditions.', focus: 'Average temperature', unit: 'Degrees Celsius (°C)' },
  { name: 'Precipitation', icon: CloudRain, tone: 'blue', description: 'Consider how shifts in rainfall can change water availability.', focus: 'Rainfall total', unit: 'Millimetres (mm)' },
  { name: 'Emissions', icon: Flame, tone: 'purple', description: 'Examine how greenhouse gas emissions relate to choices about energy and transport.', focus: 'Greenhouse gas emissions', unit: 'Tonnes of CO₂ equivalent' },
  { name: 'Land cover', icon: Trees, tone: 'green', description: 'See how forest, vegetation and built-up land shape environmental conditions.', focus: 'Area by land cover type', unit: 'Percentage of area (%)' },
] as const

export const features = [
  { title: 'Start with a baseline', description: 'Use documented reference conditions to give each scenario a point of comparison.', icon: Layers3 },
  { title: 'Explore one choice at a time', description: 'Define what changes in a scenario so you can trace each result back to its assumptions.', icon: SlidersHorizontal },
  { title: 'Interpret the differences', description: 'Read indicators with their units and consider what each result can tell you about the scenario.', icon: Leaf },
] as const

export const steps = [
  { title: 'Choose an indicator', description: 'Pick an environmental question to explore, from rainfall to land cover.' },
  { title: 'Set your assumptions', description: 'Decide what to change and which conditions you want to keep fixed.' },
  { title: 'Review the scenario', description: 'Compare the outcome with the baseline and check the assumptions behind it.' },
] as const
