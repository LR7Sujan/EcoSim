import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import { AppRoutes } from './Routes'
import '@fontsource-variable/inter'
import './index.css'
import './workspace/workspace.css'

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <AppRoutes />
  </StrictMode>,
)
