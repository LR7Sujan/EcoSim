import { useRef, useState, type FormEvent } from 'react'
import * as Dialog from '@radix-ui/react-dialog'
import { Button } from '@/components/ui/button'
import type { ScenarioSummary } from './api'

export function HistoryDialog({ row, action, onConfirm, onClose }: {
  row: ScenarioSummary
  action: 'rename' | 'delete'
  onConfirm: (name: string) => Promise<void>
  onClose: () => void
}) {
  const [name, setName] = useState(row.scenario_name)
  const [pending, setPending] = useState(false)
  const [error, setError] = useState('')
  const busy = useRef(false)
  const renaming = action === 'rename'

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (busy.current) return
    if (renaming && !name.trim()) {
      setError('Enter a scenario name.')
      return
    }
    busy.current = true
    setPending(true)
    setError('')
    try {
      await onConfirm(name.trim())
      onClose()
    } catch (failure) {
      setError(failure instanceof Error ? failure.message : 'The change could not be made.')
    } finally {
      busy.current = false
      setPending(false)
    }
  }

  return (
    <Dialog.Root open onOpenChange={open => { if (!open && !busy.current) onClose() }}>
      <Dialog.Portal>
        <Dialog.Overlay className="ws-scrim" />
        <Dialog.Content className="ws-overlay ws-modal">
          <Dialog.Title>{renaming ? 'Rename scenario' : 'Delete scenario?'}</Dialog.Title>
          <Dialog.Description className="ws-muted">{renaming ? 'Give this saved run a new name.' : `Permanently delete “${row.scenario_name}” from simulation history?`}</Dialog.Description>
          <form className="history-dialog-form" onSubmit={submit}>
            {renaming && <div className="ws-field">
              <label htmlFor="rename-scenario">Scenario name</label>
              <input id="rename-scenario" maxLength={120} value={name} onChange={event => setName(event.target.value)} disabled={pending} />
            </div>}
            {error && <p className="history-dialog-error" role="alert">{error}</p>}
            <div className="history-row-actions">
              <Dialog.Close asChild><Button variant="outline" type="button" disabled={pending}>Cancel</Button></Dialog.Close>
              <Button type="submit" disabled={pending} className={renaming ? undefined : 'history-delete-action'}>
                {pending ? 'Working…' : renaming ? 'Save name' : 'Delete scenario'}
              </Button>
            </div>
          </form>
        </Dialog.Content>
      </Dialog.Portal>
    </Dialog.Root>
  )
}
