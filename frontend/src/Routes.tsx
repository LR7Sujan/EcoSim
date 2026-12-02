import { lazy, Suspense, useLayoutEffect } from 'react'
import { BrowserRouter, Navigate, Route, Routes, useLocation } from 'react-router-dom'
import { App } from './App'
import { MissingPage } from './workspace/WorkspacePages'
import { LoadingSkeleton } from '@/components/ui/feedback'
import { dashboardPath } from './workspace/navigation'

const WorkspaceShell = lazy(() => import('./workspace/WorkspaceShell').then(module => ({ default: module.WorkspaceShell })))
const DesignSystem = lazy(() => import('./workspace/DesignSystem').then(module => ({ default: module.DesignSystem })))

const Dashboard = lazy(() => import('./workspace/dashboard/Dashboard').then(module => ({ default: module.Dashboard })))
const DataCoverage = lazy(() => import("./workspace/analytics/DataCoverage"))

const Simulator = lazy(() => import('./workspace/simulator/Simulator').then(module => ({ default: module.Simulator })))

const Comparison = lazy(() => import('./workspace/comparison/Comparison').then(module => ({ default: module.Comparison })))

const IndiaMap = lazy(() => import('./workspace/map/IndiaMap'))

const EnvironmentalData = lazy(() => import('./workspace/data/EnvironmentalData').then(module => ({ default: module.EnvironmentalData })))

const History = lazy(() => import('./workspace/history/History').then(module => ({ default: module.History })))
const SavedRun = lazy(() => import('./workspace/history/SavedRun').then(module => ({ default: module.SavedRun })))

const Reports = lazy(() => import('./workspace/reports/Reports').then(module => ({ default: module.Reports })))

const Methodology = lazy(() => import('./workspace/methodology/Methodology').then(module => ({ default: module.Methodology })))

function WorkspaceLayout() {
  return (
    <Suspense fallback={<div className="wrap py-8"><LoadingSkeleton label="Loading workspace" /></div>}>
      <WorkspaceShell />
    </Suspense>
  )
}

function LandingRoute() {
  const { hash } = useLocation()
  useLayoutEffect(() => {
    if (hash) document.getElementById(hash.slice(1))?.scrollIntoView()
    else window.scrollTo(0, 0)
  }, [hash])
  return <App />
}

export function AppRoutes() {
  return (
    <BrowserRouter>
      <Routes>
        <Route index element={<LandingRoute />} />
        <Route path="/app" element={<WorkspaceLayout />}>
          <Route index element={<Navigate to={dashboardPath} replace />} />
          <Route path="dashboard" element={<Suspense fallback={<LoadingSkeleton label="Loading dashboard" />}><Dashboard /></Suspense>} />
          <Route path="simulator" element={<Suspense fallback={<LoadingSkeleton label="Loading scenario simulator" />}><Simulator /></Suspense>} />
          <Route path="comparison" element={<Suspense fallback={<LoadingSkeleton label="Loading scenario comparison" />}><Comparison /></Suspense>} />
          <Route path="history" element={<Suspense fallback={<LoadingSkeleton label="Loading simulation history" />}><History /></Suspense>} />
          <Route path="history/:scenarioId" element={<Suspense fallback={<LoadingSkeleton label="Loading saved scenario" />}><SavedRun /></Suspense>} />
          <Route path="methodology" element={<Suspense fallback={<LoadingSkeleton label="Loading methodology" />}><Methodology /></Suspense>} />
          <Route path="reports" element={<Suspense fallback={<LoadingSkeleton label="Loading reports" />}><Reports /></Suspense>} />
          <Route path="map" element={<Suspense fallback={<LoadingSkeleton label="Loading India map" />}><IndiaMap /></Suspense>} />
          <Route path="data" element={<Suspense fallback={<LoadingSkeleton label="Loading environmental data" />}><EnvironmentalData /></Suspense>} />
          <Route path="coverage" element={<Suspense fallback={<LoadingSkeleton label="Loading data coverage" />}><DataCoverage /></Suspense>} />
          <Route path="design-system" element={<Suspense fallback={<LoadingSkeleton />}><DesignSystem /></Suspense>} />
          <Route path="*" element={<MissingPage />} />
        </Route>
        <Route element={<WorkspaceLayout />}>
          <Route path="*" element={<MissingPage />} />
        </Route>
      </Routes>
    </BrowserRouter>
  )
}
