import { createContext, useContext, useState, type ReactNode } from 'react'
import * as Toast from '@radix-ui/react-toast'
import { X } from 'lucide-react'

const ToastContext = createContext<((message: string) => void) | null>(null)

export function ToastProvider({ children }: { children: ReactNode }) {
  const [notification, setNotification] = useState({ message: '', id: 0 })
  const [open, setOpen] = useState(false)

  return (
    <ToastContext.Provider value={(message) => {
      setNotification(previous => ({ message, id: previous.id + 1 }))
      setOpen(true)
    }}>
      <Toast.Provider duration={4500} swipeDirection="right">
        {children}
        {notification.id > 0 && (
          <Toast.Root key={notification.id} open={open} onOpenChange={setOpen} className="ws-overlay ws-toast">
            <Toast.Title>{notification.message}</Toast.Title>
            <Toast.Close className="ws-icon-button" aria-label="Dismiss notification">
              <X size={17} aria-hidden="true" />
            </Toast.Close>
          </Toast.Root>
        )}
        <Toast.Viewport className="ws-toast-viewport" label="Notifications ({hotkey})" />
      </Toast.Provider>
    </ToastContext.Provider>
  )
}

export function useToast() {
  const notify = useContext(ToastContext)
  if (!notify) throw new Error('useToast requires ToastProvider')
  return notify
}
