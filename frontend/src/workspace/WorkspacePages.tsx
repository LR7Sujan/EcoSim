import { Link } from 'react-router-dom'
import { Button } from '@/components/ui/button'
import { ErrorState } from '@/components/ui/feedback'
import { dashboardPath } from './navigation'

export function PageIntro({ title, description }: { title: string; description: string }) {
  return (
    <div className="ws-page-intro">
      <h1>{title}</h1>
      <p className="ws-muted">{description}</p>
    </div>
  )
}

export function MissingPage() {
  return (
    <>
      <PageIntro title="Page unavailable" description="This address does not match a workspace page." />
      <ErrorState title="Page not found" description="Use the navigation or return to the workspace dashboard."
        action={<Button asChild variant="outline"><Link to={dashboardPath}>Back to dashboard</Link></Button>} />
    </>
  )
}
