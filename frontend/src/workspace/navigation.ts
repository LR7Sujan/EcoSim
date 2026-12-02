import { CircleHelp, ListChecks, Database, FileText, FlaskConical, GitCompareArrows, History, LayoutDashboard, Map } from 'lucide-react'

export const workspacePages = [
  { path: 'dashboard', title: 'Dashboard', icon: LayoutDashboard },
  { path: 'simulator', title: 'Scenario Simulator', icon: FlaskConical },
  { path: 'comparison', title: 'Scenario Comparison', icon: GitCompareArrows },
  { path: 'map', title: 'India Environmental Map', icon: Map },
  { path: 'data', title: 'Environmental Data', icon: Database },
  { path: 'coverage', title: 'Data Coverage', icon: ListChecks },
  { path: 'history', title: 'Simulation History', icon: History },
  { path: 'reports', title: 'Reports', icon: FileText },
  { path: 'methodology', title: 'About and Methodology', icon: CircleHelp },
] as const

export const dashboardPath = '/app/dashboard'
