import { useRef, useState } from 'react'
import { Link } from 'react-router-dom'
import { ArrowUpRight, Leaf, Menu, Moon, Sun, X } from 'lucide-react'

const links = [
  ['Indicators', '#indicators'],
  ['Features', '#features'],
  ['How it works', '#how-it-works'],
]

export function Brand() {
  return (
    <a className="brand" href="#top">
      <span className="brand-mark"><Leaf size={19} aria-hidden="true" /></span>
      EcoSim
    </a>
  )
}

export function Navigation({ theme, onToggleTheme }: { theme: 'light' | 'dark'; onToggleTheme: () => void }) {
  const [open, setOpen] = useState(false)
  const toggle = useRef<HTMLButtonElement>(null)

  return (
    <header className="site-header">
      <div className="wrap nav-shell" onKeyDown={(event) => {
        if (open && event.key === 'Escape') {
          setOpen(false)
          toggle.current?.focus()
        }
      }}>
        <Brand />
        <div className="site-tools">
          <button type="button" className="site-theme" onClick={onToggleTheme}
            aria-label={theme === 'dark' ? 'Switch to light mode' : 'Switch to dark mode'}>
            {theme === 'dark' ? <Sun size={19} aria-hidden="true" /> : <Moon size={19} aria-hidden="true" />}
          </button>
          <button
            ref={toggle}
            className="nav-toggle"
            type="button"
            aria-expanded={open}
            aria-controls="site-navigation"
            aria-label={open ? 'Close navigation' : 'Open navigation'}
            onClick={() => setOpen(!open)}
          >
            {open ? <X aria-hidden="true" /> : <Menu aria-hidden="true" />}
          </button>
        </div>
        <nav id="site-navigation" aria-label="Main navigation" className={open ? 'navigation open' : 'navigation'}>
          {links.map(([label, href]) => (
            <a key={href} href={href} onClick={() => setOpen(false)}>{label}</a>
          ))}
          <Link to="/app/dashboard" onClick={() => setOpen(false)}>Open workspace</Link>
          <Link className="nav-cta" to="/app/simulator" onClick={() => setOpen(false)}>
            Start Simulation <ArrowUpRight size={16} aria-hidden="true" />
          </Link>
        </nav>
      </div>
    </header>
  )
}
