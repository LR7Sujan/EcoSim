import { useId, type ReactNode } from 'react'
import { CircleAlert, Inbox, type LucideIcon } from 'lucide-react'

export function MetricCard({ title, value, description, icon: Icon }: {
  title: string
  value: ReactNode
  description: string
  icon: LucideIcon
}) {
  return (
    <article className="ws-card metric-card">
      <span className="ws-icon"><Icon size={20} aria-hidden="true" /></span>
      <h2>{title}</h2>
      <p className="metric-value">{value}</p>
      <p className="ws-muted">{description}</p>
    </article>
  )
}

export function ChartContainer({ title, description, children }: {
  title: string
  description: string
  children: ReactNode
}) {
  const id = useId()
  return (
    <section className="ws-card chart-card" aria-labelledby={id}>
      <div className="chart-heading"><h2 id={id}>{title}</h2><p className="ws-muted">{description}</p></div>
      {children}
    </section>
  )
}

export function EmptyState({ title, description, icon: Icon = Inbox, action }: {
  title: string
  description: string
  icon?: LucideIcon
  action?: ReactNode
}) {
  return (
    <div className="ws-empty">
      <span className="ws-icon"><Icon size={22} aria-hidden="true" /></span>
      <h3>{title}</h3>
      <p className="ws-muted">{description}</p>
      {action}
    </div>
  )
}

export function ErrorState({ title, description, action }: {
  title: string
  description: string
  action?: ReactNode
}) {
  return (
    <div className="ws-error">
      <div role="alert">
        <h3><CircleAlert size={18} aria-hidden="true" /> {title}</h3>
        <p>{description}</p>
      </div>
      {action}
    </div>
  )
}

export function LoadingSkeleton({ label = 'Loading content' }: { label?: string }) {
  return (
    <div className="ws-skeleton" role="status">
      <span className="sr-only">{label}</span>
      <span aria-hidden="true" /><span aria-hidden="true" /><span aria-hidden="true" />
    </div>
  )
}
