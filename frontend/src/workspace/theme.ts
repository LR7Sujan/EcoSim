import { useLayoutEffect, useState } from 'react'

const storageKey = 'ecosim-theme'
type Theme = 'light' | 'dark'

function initialTheme(): Theme {
  try {
    const stored = localStorage.getItem(storageKey)
    if (stored === 'light' || stored === 'dark') return stored
  } catch {
    // Preferences are still usable for the current visit.
  }
  return matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light'
}

export function useWorkspaceTheme() {
  const [theme, setTheme] = useState(initialTheme)

  useLayoutEffect(() => {
    document.documentElement.dataset.workspaceTheme = theme
    try {
      localStorage.setItem(storageKey, theme)
    } catch {
      // Storage can be disabled in private or embedded contexts.
    }
    return () => { delete document.documentElement.dataset.workspaceTheme }
  }, [theme])

  return { theme, toggleTheme: () => setTheme(previous => previous === 'light' ? 'dark' : 'light') }
}
