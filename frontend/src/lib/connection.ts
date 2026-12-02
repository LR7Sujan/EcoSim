import { useSyncExternalStore } from 'react'
import { checkHealth } from './api'

export type ConnectionState = 'initializing' | 'connected' | 'reconnecting' | 'unavailable'

export interface ConnectionSnapshot {
  state: ConnectionState
  attempt: number
  lastCheckedAt: number | null
}

const BACKOFF_DELAYS_MS = [1000, 2000, 4000, 8000]
const INACTIVITY_RECHECK_MS = 30_000

let snapshot: ConnectionSnapshot = {
  state: 'initializing',
  attempt: 0,
  lastCheckedAt: null,
}

const listeners = new Set<() => void>()
let activeController: AbortController | null = null
let activePromise: Promise<boolean> | null = null
let listenersAttached = false

function emit() {
  for (const listener of listeners) listener()
}

function setSnapshot(next: Partial<ConnectionSnapshot>) {
  snapshot = { ...snapshot, ...next }
  emit()
}

function sleep(ms: number, signal: AbortSignal): Promise<void> {
  return new Promise((resolve, reject) => {
    if (signal.aborted) {
      reject(new DOMException('Aborted', 'AbortError'))
      return
    }
    const timer = window.setTimeout(() => {
      signal.removeEventListener('abort', onAbort)
      resolve()
    }, ms)
    const onAbort = () => {
      window.clearTimeout(timer)
      reject(new DOMException('Aborted', 'AbortError'))
    }
    signal.addEventListener('abort', onAbort, { once: true })
  })
}

async function runConnectionCycle(force = false): Promise<boolean> {
  if (activePromise && !force) return activePromise
  if (force && activeController) {
    activeController.abort()
    activeController = null
    activePromise = null
  }

  const controller = new AbortController()
  activeController = controller

  const wasConnected = snapshot.state === 'connected'
  setSnapshot({
    state: wasConnected ? 'reconnecting' : 'initializing',
    attempt: 0,
  })

  const promise = (async () => {
    for (let i = 0; i <= BACKOFF_DELAYS_MS.length; i++) {
      if (controller.signal.aborted) return false
      setSnapshot({
        state: i === 0 && !wasConnected ? 'initializing' : 'reconnecting',
        attempt: i + 1,
      })

      try {
        await checkHealth(controller.signal, 30_000)
        if (controller.signal.aborted) return false
        setSnapshot({ state: 'connected', lastCheckedAt: Date.now() })
        return true
      } catch {
        if (controller.signal.aborted) return false
        if (i < BACKOFF_DELAYS_MS.length) {
          setSnapshot({ state: 'reconnecting' })
          try {
            await sleep(BACKOFF_DELAYS_MS[i], controller.signal)
          } catch {
            return false
          }
        }
      }
    }

    if (!controller.signal.aborted) {
      setSnapshot({ state: 'unavailable', lastCheckedAt: Date.now() })
    }
    return false
  })().finally(() => {
    if (activeController === controller) {
      activeController = null
      activePromise = null
    }
  })

  activePromise = promise
  return promise
}

function attachBrowserListeners() {
  if (listenersAttached || typeof window === 'undefined') return
  listenersAttached = true

  window.addEventListener('online', () => {
    if (snapshot.state !== 'connected') {
      void runConnectionCycle(true)
    }
  })

  document.addEventListener('visibilitychange', () => {
    if (document.visibilityState !== 'visible') return
    const elapsed = snapshot.lastCheckedAt ? Date.now() - snapshot.lastCheckedAt : Infinity
    if (snapshot.state !== 'connected' || elapsed > INACTIVITY_RECHECK_MS) {
      void runConnectionCycle(false)
    }
  })
}

export function ensureBackendConnected(): Promise<boolean> {
  attachBrowserListeners()
  if (snapshot.state === 'connected') return Promise.resolve(true)
  return runConnectionCycle(false)
}

export function recheckBackend(): Promise<boolean> {
  attachBrowserListeners()
  return runConnectionCycle(true)
}

export function getConnectionSnapshot(): ConnectionSnapshot {
  return snapshot
}

export function subscribeConnection(listener: () => void): () => void {
  attachBrowserListeners()
  listeners.add(listener)
  return () => listeners.delete(listener)
}

export function useBackendConnection(): ConnectionSnapshot {
  return useSyncExternalStore(subscribeConnection, getConnectionSnapshot, getConnectionSnapshot)
}
