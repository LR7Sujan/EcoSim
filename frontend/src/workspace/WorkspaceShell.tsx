import { useEffect, useId, useRef, useState } from 'react'
import { Link, NavLink, Outlet, useLocation } from 'react-router-dom'
import { ChevronRight, Leaf, Menu, Moon, PanelLeftClose, PanelLeftOpen, SlidersHorizontal, Sun, X } from 'lucide-react'
import { LayoutGroup, MotionConfig, motion, useReducedMotion } from 'framer-motion'
import * as Dialog from '@radix-ui/react-dialog'
import * as Tooltip from '@radix-ui/react-tooltip'
import { HelpTooltip } from '@/components/ui/overlays'
import { ToastProvider } from '@/components/ui/toast'
import { dashboardPath, workspacePages } from './navigation'
import { useWorkspaceTheme } from './theme'
import { CurrentScenarioProvider } from './simulator/current-scenario'
import { LocationProvider, useStudyLocation } from "./location/LocationContext"
import { LocationPicker } from "./location/LocationPicker"

function WorkspaceNav({ collapsed = false, onNavigate }: { collapsed?: boolean; onNavigate?: () => void }) {
  const groupId = useId()
  return (
    <LayoutGroup id={groupId}>
      <nav className="ws-nav" aria-label="Workspace navigation">
        {workspacePages.map(({ path, title, icon: Icon }) => {
          const link = (
            <NavLink to={`/app/${path}`} end={path !== 'history'} onClick={onNavigate} aria-label={collapsed ? title : undefined}>
              {({ isActive }) => (
                <>
                  {isActive && <motion.span className="ws-active" layoutId="active-page" transition={{ duration: 0.22, ease: 'easeOut' }} aria-hidden="true" />}
                  <Icon size={19} aria-hidden="true" />
                  {!collapsed && <span>{title}</span>}
                </>
              )}
            </NavLink>
          )

          return collapsed
            ? <HelpTooltip key={path} label={title}>{link}</HelpTooltip>
            : <div key={path}>{link}</div>
        })}
      </nav>
    </LayoutGroup>
  )
}

function WorkspaceBrand({ compact = false, onNavigate }: { compact?: boolean; onNavigate?: () => void }) {
  return (
    <Link className="ws-brand" to="/"
      aria-label="EcoSim home" onClick={onNavigate}>
      <span><Leaf size={19} aria-hidden="true" /></span>
      {!compact && 'EcoSim'}
    </Link>
  )
}

function MobileDrawer() {
  const [open, setOpen] = useState(false)
  useEffect(() => {
    const desktop = matchMedia('(min-width: 901px)')
    const closeOnDesktop = () => { if (desktop.matches) setOpen(false) }
    desktop.addEventListener('change', closeOnDesktop)
    return () => desktop.removeEventListener('change', closeOnDesktop)
  }, [])

  return (
    <Dialog.Root open={open} onOpenChange={setOpen}>
      <Dialog.Trigger className="ws-icon-button ws-drawer-trigger" aria-label="Open workspace navigation">
        <Menu size={21} aria-hidden="true" />
      </Dialog.Trigger>
      <Dialog.Portal>
        <Dialog.Overlay className="ws-scrim" />
        <Dialog.Content className="ws-overlay ws-drawer">
          <Dialog.Title className="sr-only">Workspace navigation</Dialog.Title>
          <Dialog.Description className="sr-only">Choose an EcoSim workspace page.</Dialog.Description>
          <div className="ws-drawer-top">
            <WorkspaceBrand onNavigate={() => setOpen(false)} />
            <Dialog.Close className="ws-icon-button" aria-label="Close workspace navigation">
              <X size={21} aria-hidden="true" />
            </Dialog.Close>
          </div>
          <WorkspaceNav onNavigate={() => setOpen(false)} />
        </Dialog.Content>
      </Dialog.Portal>
    </Dialog.Root>
  )
}

function LocationWorkspace({ pathname }: { pathname: string }) {
  const { place } = useStudyLocation()
  const usesPicker = /^\/app\/(dashboard|simulator|data|comparison|reports)\/?$/.test(pathname)
  return <>
    {(usesPicker || /^\/app\/map\/?$/.test(pathname)) && <LocationPicker />}
    <Outlet key={usesPicker ? place?.id : undefined} />
  </>
}

export function WorkspaceShell() {
  const [collapsed, setCollapsed] = useState(false)
  const { theme, toggleTheme } = useWorkspaceTheme()
  const { pathname } = useLocation()
  const routePath = pathname.replace(/\/$/, '')
  const current = workspacePages.find(({ path }) => routePath === `/app/${path}`)
  const title = current?.title ?? (routePath.startsWith('/app/history/') ? 'Saved Scenario' : routePath === '/app/design-system' ? 'Design system' : 'Page unavailable')
  const reducedMotion = useReducedMotion()
  const content = useRef<HTMLElement>(null)
  const previousPath = useRef(pathname)

  useEffect(() => {
    document.title = `${title} | EcoSim`
    return () => { document.title = 'EcoSim | Environmental and Climate Scenario Simulator' }
  }, [title])

  useEffect(() => {
    window.scrollTo(0, 0)
    if (previousPath.current !== pathname) content.current?.focus({ preventScroll: true })
    previousPath.current = pathname
  }, [pathname])

  return (
    <MotionConfig reducedMotion="user">
      <Tooltip.Provider delayDuration={300}>
        <ToastProvider>
          <div className="workspace">
            <a className="skip-link" href="#workspace-content">Skip to content</a>
            <motion.aside
              className="ws-sidebar"
              initial={false}
              animate={{ width: collapsed ? 76 : 232 }}
              transition={{ duration: reducedMotion ? 0 : 0.23, ease: 'easeInOut' }}
            >
              <WorkspaceBrand compact={collapsed} />
              <WorkspaceNav collapsed={collapsed} />
              <button className="ws-sidebar-toggle" type="button" onClick={() => setCollapsed(!collapsed)}
                aria-label={collapsed ? 'Expand sidebar' : 'Collapse sidebar'} aria-expanded={!collapsed}>
                {collapsed ? <PanelLeftOpen size={19} aria-hidden="true" /> : <PanelLeftClose size={19} aria-hidden="true" />}
                {!collapsed && <span>Collapse sidebar</span>}
              </button>
            </motion.aside>

            <div className="ws-column">
              <header className="ws-header">
                <div className="ws-header-start">
                  <MobileDrawer />
                  <nav aria-label="Breadcrumb" className="ws-breadcrumb">
                    <Link to={dashboardPath}>Workspace</Link>
                    <ChevronRight size={15} aria-hidden="true" />
                    <span aria-current="page">{title}</span>
                  </nav>
                </div>
                <div className="ws-header-actions">
                  <HelpTooltip label="Design system">
                    <Link to="/app/design-system" aria-label="Design system" className="ws-icon-button">
                      <SlidersHorizontal size={18} aria-hidden="true" />
                    </Link>
                  </HelpTooltip>
                  <HelpTooltip label={theme === 'dark' ? 'Switch to light mode' : 'Switch to dark mode'}>
                    <button className="ws-icon-button" type="button" onClick={toggleTheme}
                      aria-label={theme === 'dark' ? 'Switch to light mode' : 'Switch to dark mode'}>
                      {theme === 'dark' ? <Sun size={19} aria-hidden="true" /> : <Moon size={19} aria-hidden="true" />}
                    </button>
                  </HelpTooltip>
                </div>
              </header>
              <main id="workspace-content" className="ws-main" tabIndex={-1} ref={content}>
                <LocationProvider><CurrentScenarioProvider>
                  <motion.div
                    key={pathname}
                    initial={reducedMotion ? false : { opacity: 0, y: 8 }}
                    animate={{ opacity: 1, y: 0 }}
                    transition={{ duration: 0.24 }}
                  >
                    <LocationWorkspace pathname={pathname} />
                  </motion.div>
                </CurrentScenarioProvider></LocationProvider>
              </main>
            </div>
          </div>
        </ToastProvider>
      </Tooltip.Provider>
    </MotionConfig>
  )
}
