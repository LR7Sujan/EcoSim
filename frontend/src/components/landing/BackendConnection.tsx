import { useEffect, useState } from 'react'
import { ArrowUpRight, RefreshCw } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { apiBaseUrl, checkHealth } from '@/lib/api'

const health = {
  checking: { title: 'Checking connection…', detail: 'Contacting the EcoSim API.', color: 'bg-amber-500' },
  online: { title: 'API connected', detail: 'FastAPI responded to the health check.', color: 'bg-emerald-600' },
  offline: { title: 'API unavailable', detail: 'Check that FastAPI is running, then try again.', color: 'bg-red-600' },
} as const

export function BackendConnection() {
  const [status, setStatus] = useState<keyof typeof health>('checking')
  const [attempt, setAttempt] = useState(0)

  useEffect(() => {
    const controller = new AbortController()
    checkHealth(controller.signal).then(
      () => { if (!controller.signal.aborted) setStatus('online') },
      () => { if (!controller.signal.aborted) setStatus('offline') },
    )
    return () => controller.abort()
  }, [attempt])

  const current = health[status]

  return (
    <div className="connection wrap">
      <h2 className="text-lg font-semibold">Backend connection</h2>
      <div role="status" className="mt-4">
        <p className="flex items-center gap-2 font-medium">
          <span aria-hidden="true" className={`size-2.5 rounded-full ${current.color}`} />
          {current.title}
        </p>
        <p className="mt-1 text-sm text-muted-foreground">{current.detail}</p>
      </div>
      <div className="mt-5 flex flex-wrap gap-3">
        <Button
          type="button"
          disabled={status === 'checking'}
          onClick={() => {
            setStatus('checking')
            setAttempt((previous) => previous + 1)
          }}
        >
          <RefreshCw size={16} aria-hidden="true" /> Check again
        </Button>
        <Button asChild variant="outline">
          <a href={`${apiBaseUrl}/docs`}>
            API docs <ArrowUpRight size={16} aria-hidden="true" />
          </a>
        </Button>
      </div>
    </div>
  )
}
