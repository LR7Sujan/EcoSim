import { apiBaseUrl } from '@/lib/api'

export type ReportFormat = 'pdf' | 'csv' | 'json'

export async function downloadReport(id: string, format: ReportFormat, signal: AbortSignal) {
  const response = await fetch(`${apiBaseUrl}/api/scenarios/${encodeURIComponent(id)}/reports/${format}`, {
    cache: 'no-store', signal: AbortSignal.any([signal, AbortSignal.timeout(30000)]),
  })
  if (!response.ok) {
    const data = await response.json().catch(() => null)
    throw new Error(typeof data?.error?.message === 'string' ? data.error.message : `Download failed (HTTP ${response.status}).`)
  }

  const blob = await response.blob()
  const url = URL.createObjectURL(blob)
  const link = document.createElement('a')
  link.href = url
  link.download = `ecosim-${id}.${format}`
  link.click()
  window.setTimeout(() => URL.revokeObjectURL(url), 1000)
}
