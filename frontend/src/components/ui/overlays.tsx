import type { ReactElement, ReactNode } from 'react'
import * as Dialog from '@radix-ui/react-dialog'
import * as Tooltip from '@radix-ui/react-tooltip'
import { X } from 'lucide-react'

export function Modal({ trigger, title, description, children }: {
  trigger: ReactElement
  title: string
  description: string
  children?: ReactNode
}) {
  return (
    <Dialog.Root>
      <Dialog.Trigger asChild>{trigger}</Dialog.Trigger>
      <Dialog.Portal>
        <Dialog.Overlay className="ws-scrim" />
        <Dialog.Content className="ws-overlay ws-modal">
          <Dialog.Title>{title}</Dialog.Title>
          <Dialog.Description className="ws-muted">{description}</Dialog.Description>
          {children}
          <Dialog.Close className="ws-icon-button ws-close" aria-label="Close dialog">
            <X size={20} aria-hidden="true" />
          </Dialog.Close>
        </Dialog.Content>
      </Dialog.Portal>
    </Dialog.Root>
  )
}

export function HelpTooltip({ children, label }: { children: ReactElement, label: string }) {
  return (
    <Tooltip.Root>
      <Tooltip.Trigger asChild>{children}</Tooltip.Trigger>
      <Tooltip.Portal>
        <Tooltip.Content className="ws-overlay ws-tooltip" sideOffset={8}>
          {label}
          <Tooltip.Arrow />
        </Tooltip.Content>
      </Tooltip.Portal>
    </Tooltip.Root>
  )
}
