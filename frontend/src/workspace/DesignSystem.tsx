import { useState } from 'react'
import { CircleHelp } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { TextInput, Slider } from '@/components/ui/fields'
import { EmptyState, ErrorState, LoadingSkeleton } from '@/components/ui/feedback'
import { HelpTooltip, Modal } from '@/components/ui/overlays'
import { useToast } from '@/components/ui/toast'
import { PageIntro } from './WorkspacePages'

export function DesignSystem() {
  const [name, setName] = useState('')
  const [level, setLevel] = useState(50)
  const [showError, setShowError] = useState(true)
  const notify = useToast()

  return (
    <>
      <PageIntro title="Design system" description="Try the reusable controls and feedback states used across the workspace." />
      <div className="ws-design-grid">
        <section className="ws-card ws-demo">
          <h2>Controls</h2>
          <TextInput label="Example name" placeholder="Type a name" value={name} onChange={event => setName(event.target.value)} />
          <Slider label={`Example level · ${level}%`} min={0} max={100} value={level} onChange={event => setLevel(event.target.valueAsNumber)} />
          <div className="ws-demo-actions">
            <Button type="button" onClick={() => notify(name.trim() ? `Preview ready for ${name.trim()}` : 'Preview ready')}>Show notification</Button>
            <HelpTooltip label="The example inputs only affect this demo.">
              <button className="ws-icon-button" type="button" aria-label="About these inputs"><CircleHelp size={19} aria-hidden="true" /></button>
            </HelpTooltip>
          </div>
        </section>
        <section className="ws-card ws-demo">
          <h2>Dialogs and loading</h2>
          <Modal title="Example dialog" description="This dialog previews the current example inputs."
            trigger={<Button type="button" variant="outline">Open example dialog</Button>}>
            <dl className="ws-preview-values">
              <dt>Name</dt><dd>{name.trim() || 'Untitled'}</dd>
              <dt>Level</dt><dd>{level}%</dd>
            </dl>
          </Modal>
          <LoadingSkeleton label="Example loading skeleton" />
        </section>
        <section className="ws-card">
          <EmptyState title="Example empty state" description="A brief explanation tells users what will appear here." />
        </section>
        <section className="ws-card ws-demo">
          <h2>Recoverable feedback</h2>
          {showError ? (
            <ErrorState title="Example error" description="An error message explains what happened and gives users a way to recover."
              action={<Button type="button" variant="outline" onClick={() => {
                setShowError(false)
                notify('Example error cleared')
              }}>Recover</Button>} />
          ) : (
            <Button type="button" variant="outline" onClick={() => setShowError(true)}>Show example error</Button>
          )}
        </section>
      </div>
    </>
  )
}
