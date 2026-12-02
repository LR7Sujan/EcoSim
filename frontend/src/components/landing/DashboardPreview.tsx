import { useState } from 'react'
import { LayoutDashboard } from 'lucide-react'
import { motion } from 'framer-motion'
import { indicators } from './content'
import { rise } from './animation'

export function DashboardPreview() {
  const [selected, setSelected] = useState<(typeof indicators)[number]>(indicators[0])
  const Icon = selected.icon

  return (
    <motion.section id="dashboard" tabIndex={-1} variants={rise} className="preview" aria-labelledby="preview-title">
      <div className="preview-header">
        <span className="preview-mark"><LayoutDashboard size={18} aria-hidden="true" /></span>
        <div>
          <h2 id="preview-title">Dashboard preview</h2>
          <p>Explore environmental indicators</p>
        </div>
      </div>
      <div className="preview-body">
        <fieldset className="indicator-picker">
          <legend>Choose a preview indicator</legend>
          <div className="picker-grid">
            {indicators.map((indicator) => (
              <label className="picker-option" key={indicator.name}>
                <input
                  className="sr-only"
                  type="radio"
                  name="preview-indicator"
                  checked={selected === indicator}
                  onChange={() => setSelected(indicator)}
                />
                <indicator.icon size={16} aria-hidden="true" />
                {indicator.name}
              </label>
            ))}
          </div>
        </fieldset>
        <div className="preview-detail" aria-live="polite">
          <div className={`indicator-icon ${selected.tone}`}><Icon size={25} aria-hidden="true" /></div>
          <div>
            <h3>{selected.focus}</h3>
            <p>{selected.description}</p>
            <span className="unit">Unit · {selected.unit}</span>
          </div>
        </div>
        <p className="preview-note">Indicator guide · no observations loaded</p>
      </div>
    </motion.section>
  )
}
