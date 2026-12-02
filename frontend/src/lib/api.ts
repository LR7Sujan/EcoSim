export const apiBaseUrl = (import.meta.env.VITE_API_BASE_URL ?? 'http://localhost:8000')
  .trim()
  .replace(/\/+$/, '')

export async function checkHealth(signal: AbortSignal): Promise<void> {
  const response = await fetch(`${apiBaseUrl}/api/health`, {
    signal: AbortSignal.any([signal, AbortSignal.timeout(5000)]),
    cache: 'no-store',
    headers: { Accept: 'application/json' },
  })
  if (!response.ok) throw new Error(`API returned HTTP ${response.status}`)

  const payload = await response.json()
  if (payload?.status !== 'ok' || payload?.service !== 'ecosim-api') {
    throw new Error('Unexpected health response')
  }
}
