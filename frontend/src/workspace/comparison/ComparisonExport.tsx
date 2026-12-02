import { useState } from 'react'
import { Download } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { apiBaseUrl } from '@/lib/api'
import { useToast } from '@/components/ui/toast'

export function ComparisonExport({ path, request }: {
  path: 'comparison' | 'geographic-comparison'
  request: object
}) {
  const [pending, setPending] = useState(false)
  const notify = useToast()
  async function download(format: 'pdf' | 'csv') {
    setPending(true)
    try {
      const response = await fetch(`${apiBaseUrl}/api/simulations/${path}/export/${format}`, {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(request), signal: AbortSignal.timeout(30000),
      })
      if (!response.ok) throw new Error('Export unavailable')
      const url = URL.createObjectURL(await response.blob())
      const anchor = document.createElement('a')
      anchor.href = url
      anchor.download = `ecosim-comparison.${format}`
      anchor.click()
      window.setTimeout(() => URL.revokeObjectURL(url), 1000)
      notify(`Comparison ${format.toUpperCase()} downloaded`)
    } catch {
      notify('Could not export this comparison. Please try again.')
    } finally { setPending(false) }
  }
  return <div className="cmp-actions" aria-label="Comparison exports">
    <Button type="button" disabled={pending} variant="outline" onClick={() => void download('pdf')}><Download size={16} /> Export PDF</Button>
    <Button type="button" disabled={pending} onClick={() => void download('csv')}><Download size={16} /> Export CSV</Button>
  </div>
}
