import { CloudRain, Thermometer, Trees } from 'lucide-react'

export const indicatorInfo = {
  temperature: { label: 'Average annual temperature', icon: Thermometer },
  rainfall: { label: 'Annual rainfall', icon: CloudRain },
  forest_cover: { label: 'Forest cover', icon: Trees },
} as const

