import { useEffect } from 'react'
import { ArrowUpRight, LoaderCircle, RefreshCw } from 'lucide-react'
import { motion, useReducedMotion } from 'framer-motion'
import { Button } from '@/components/ui/button'
import { apiBaseUrl } from '@/lib/api'
import { ensureBackendConnected, recheckBackend, useBackendConnection, type ConnectionState } from '@/lib/connection'

const statusCopy: Record<ConnectionState, { title: string; detail: string; dot: string; spin?: boolean }> = {
  initializing: {
    title: 'Connecting to EcoSim',
    detail: 'Initializing environmental services...',
    dot: 'bg-amber-500',
    spin: true,
  },
  connected: {
    title: 'API connected',
    detail: 'Environmental services are ready.',
    dot: 'bg-emerald-600',
  },
  reconnecting: {
    title: 'Reconnecting to EcoSim',
    detail: 'Establishing the backend connection automatically.',
    dot: 'bg-amber-500',
    spin: true,
  },
  unavailable: {
    title: 'API unavailable',
    detail: 'Check that FastAPI is running, then try again.',
    dot: 'bg-red-600',
  },
}

export function BackendConnection() {
  const { state } = useBackendConnection()
  const reduce = useReducedMotion()

  useEffect(() => {
    void ensureBackendConnected()
  }, [])

  const current = statusCopy[state]
  const busy = state === 'initializing' || state === 'reconnecting'

  return (
    <div className="connection wrap">
      <h2 className="text-lg font-semibold">Backend connection</h2>
      <motion.div
        key={state}
        role="status"
        aria-live="polite"
        className="mt-4"
        initial={reduce ? false : { opacity: 0, y: 4 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.2 }}
      >
        <p className="flex items-center gap-2 font-medium">
          {current.spin ? (
            <LoaderCircle size={15} aria-hidden="true" className="animate-spin text-amber-500" />
          ) : (
            <span aria-hidden="true" className={`size-2.5 rounded-full ${current.dot}`} />
          )}
          {current.title}
        </p>
        <p className="mt-1 text-sm text-muted-foreground">{current.detail}</p>
      </motion.div>
      <div className="mt-5 flex flex-wrap gap-3">
        <Button type="button" disabled={busy} onClick={() => void recheckBackend()}>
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
