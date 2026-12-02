import { useEffect, useState } from 'react'
import { getBaseline, type Baseline } from '../data/api'

export function useDashboardData(region: string) {
  const [result, setResult] = useState<{ region: string; value?: Baseline }>()
  const [attempt, setAttempt] = useState(0)

  useEffect(() => {
    if (!region) return
    const controller = new AbortController()
    getBaseline(region, AbortSignal.any([controller.signal, AbortSignal.timeout(8000)]))
      .then(value => { if (!controller.signal.aborted) setResult({ region, value }) })
      .catch(() => { if (!controller.signal.aborted) setResult({ region }) })
    return () => controller.abort()
  }, [region, attempt])

  const active = result?.region === region ? result : undefined
  return { data: active?.value, error: !!active && !active.value,
    retry: () => { setResult(undefined); setAttempt(previous => previous + 1) } }
}
