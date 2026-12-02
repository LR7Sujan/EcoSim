export const apiBaseUrl = (import.meta.env.VITE_API_BASE_URL ?? 'http://localhost:8000')
  .trim()
  .replace(/\/+$/, '')

const INITIAL_TIMEOUT_MS = 30_000
const RETRY_DELAYS_MS = [1000, 2000, 4000]

export async function checkHealth(signal: AbortSignal, timeoutMs = INITIAL_TIMEOUT_MS): Promise<void> {
  const response = await fetch(`${apiBaseUrl}/api/health`, {
    signal: AbortSignal.any([signal, AbortSignal.timeout(timeoutMs)]),
    cache: 'no-store',
    headers: { Accept: 'application/json' },
  })
  if (!response.ok) throw new Error(`API returned HTTP ${response.status}`)

  const payload = await response.json()
  if (payload?.status !== 'ok' || payload?.service !== 'ecosim-api') {
    throw new Error('Unexpected health response')
  }
}

function sleep(ms: number, signal?: AbortSignal): Promise<void> {
  return new Promise((resolve, reject) => {
    if (signal?.aborted) {
      reject(signal.reason ?? new DOMException('Aborted', 'AbortError'))
      return
    }
    const timer = window.setTimeout(() => {
      signal?.removeEventListener('abort', onAbort)
      resolve()
    }, ms)
    const onAbort = () => {
      window.clearTimeout(timer)
      reject(signal?.reason ?? new DOMException('Aborted', 'AbortError'))
    }
    signal?.addEventListener('abort', onAbort, { once: true })
  })
}

/**
 * Fetches a read-only resource with automatic exponential-backoff retries on
 * transient network errors or 502/503/504 cold-start responses.
 * Never retries non-idempotent mutation methods.
 */
export async function fetchWithRecovery(input: RequestInfo | URL, init?: RequestInit): Promise<Response> {
  const method = (init?.method ?? 'GET').toUpperCase()
  const isReadOnly = method === 'GET' || method === 'HEAD'
  const externalSignal = init?.signal ?? undefined

  if (!isReadOnly) {
    return fetch(input, init)
  }

  let lastError: unknown
  for (let attempt = 0; attempt <= RETRY_DELAYS_MS.length; attempt++) {
    if (externalSignal?.aborted) {
      throw externalSignal.reason ?? new DOMException('Aborted', 'AbortError')
    }
    try {
      const timeoutSignal = AbortSignal.timeout(INITIAL_TIMEOUT_MS)
      const signal = externalSignal ? AbortSignal.any([externalSignal, timeoutSignal]) : timeoutSignal
      const response = await fetch(input, { ...init, signal })
      if (response.status >= 502 && response.status <= 504 && attempt < RETRY_DELAYS_MS.length) {
        await sleep(RETRY_DELAYS_MS[attempt], externalSignal)
        continue
      }
      return response
    } catch (err) {
      if (externalSignal?.aborted) throw err
      lastError = err
      if (attempt < RETRY_DELAYS_MS.length) {
        await sleep(RETRY_DELAYS_MS[attempt], externalSignal)
        continue
      }
    }
  }
  throw lastError
}
