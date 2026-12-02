import { createContext, useContext, useState, type ReactNode } from 'react'
import type { ScenarioRequest } from './api'

type CurrentScenario = {
  custom: ScenarioRequest | null
  setCustom: (value: ScenarioRequest | null) => void
}

const CurrentScenarioContext = createContext<CurrentScenario | null>(null)

export function CurrentScenarioProvider({ children }: { children: ReactNode }) {
  const [custom, setCustom] = useState<ScenarioRequest | null>(null)
  return <CurrentScenarioContext.Provider value={{ custom, setCustom }}>{children}</CurrentScenarioContext.Provider>
}

export function useCurrentScenario() {
  const state = useContext(CurrentScenarioContext)
  if (!state) throw new Error('CurrentScenarioProvider is required.')
  return state
}
