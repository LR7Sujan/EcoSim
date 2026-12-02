import { ArrowRight, ChartNoAxesCombined, Database, FileBarChart2, Leaf, Settings2, Terminal } from 'lucide-react'
import { motion, useReducedMotion } from 'framer-motion'

const stages = [
  { name: 'Baseline Environmental Data', description: 'Load source-labeled records for the selected region.', icon: Database },
  { name: 'User Assumptions', description: 'Enter changes in temperature, rainfall and forest cover.', icon: Settings2 },
  { name: 'Python Simulation Engine', description: 'Validate the inputs and apply one formula per indicator.', icon: Terminal },
  { name: 'Calculated Results', description: 'Show the adjusted values and differences from the baseline.', icon: ChartNoAxesCombined },
  { name: 'Environmental Insights', description: 'Explain the direction of change and suggest actions to consider.', icon: Leaf },
  { name: 'Visualization and Reports', description: 'Compare the values in charts and export saved scenarios.', icon: FileBarChart2 },
] as const

export function Workflow() {
  const reduce = useReducedMotion()
  return (
    <figure className="method-workflow">
      <figcaption>From a regional baseline to an explainable scenario</figcaption>
      <ol className="method-stages" role="list">
        {stages.map(({ name, description, icon: Icon }, index) => (
          <motion.li key={name}
            initial={reduce ? false : { opacity: 0, y: 7 }}
            whileInView={{ opacity: 1, y: 0 }} viewport={{ once: true, amount: 0.3 }}
            transition={{ duration: reduce ? 0 : 0.23, delay: reduce ? 0 : index * 0.065 }}>
            <div className="method-stage-top">
              <span className="ws-icon"><Icon size={19} aria-hidden="true" /></span>
              <span className="method-stage-number">Step {index + 1}</span>
            </div>
            <h3>{name}</h3>
            <p>{description}</p>
            {index < stages.length - 1 && <ArrowRight className="method-stage-arrow" size={21} aria-hidden="true" />}
          </motion.li>
        ))}
      </ol>
    </figure>
  )
}
