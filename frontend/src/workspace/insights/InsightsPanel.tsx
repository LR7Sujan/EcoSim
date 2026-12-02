import { useId } from 'react'
import { ArrowDown, ArrowRight, ArrowUp, Leaf } from 'lucide-react'
import { motion, useReducedMotion } from 'framer-motion'
import { indicatorInfo } from '../data/indicators'
import type { EnvironmentalInsights } from './types'
import './insights.css'

const directionIcon = { increasing: ArrowUp, decreasing: ArrowDown, unchanged: ArrowRight }

export function InsightsPanel({ insights }: { insights: EnvironmentalInsights }) {
  const heading = useId()
  const reducedMotion = useReducedMotion()

  return (
    <section className="eco-insights" aria-labelledby={heading}>
      <h2 id={heading}>Environmental insights</h2>
      <p className="ws-muted">{insights.educational_note}</p>
      <div className="eco-insight-grid">
        {insights.indicators.map((insight, index) => {
          const { icon: Icon, label } = indicatorInfo[insight.indicator]
          const DirectionIcon = directionIcon[insight.direction]
          return (
            <motion.article key={insight.rule_id} className="eco-insight-card"
              initial={reducedMotion ? false : { opacity: 0, y: 5 }} animate={{ opacity: 1, y: 0 }}
              transition={{ duration: reducedMotion ? 0 : 0.22, delay: reducedMotion ? 0 : index * 0.04 }}>
              <h3><Icon size={17} aria-hidden="true" /> {label}</h3>
              <p className="eco-insight-status"><DirectionIcon size={14} aria-hidden="true" /> {insight.status}</p>
              <p className="ws-muted">{insight.summary}</p>
              <details>
                <summary>Why this matters</summary>
                <p>{insight.explanation}</p>
              </details>
            </motion.article>
          )
        })}
      </div>
      <h3 className="eco-actions-title"><Leaf size={17} aria-hidden="true" /> Sustainability recommendations</h3>
      {insights.recommendations.length === 0 ? (
        <p className="ws-muted">The scenario values match the baseline. Change an assumption and run a scenario to explore possible actions.</p>
      ) : (
        <ul className="eco-recommendations">
          {insights.recommendations.map(item => (
            <motion.li key={`${item.id}:${item.triggered_by.join(',')}`}
              initial={reducedMotion ? false : { opacity: 0 }} animate={{ opacity: 1 }}
              transition={{ duration: reducedMotion ? 0 : 0.22 }}>
              <h4>{item.title}</h4>
              <p className="ws-muted">{item.action}</p>
              <details>
                <summary>Why it was suggested</summary>
                <ul>
                  {insights.indicators.filter(insight => item.triggered_by.includes(insight.rule_id)).map(insight => (
                    <li key={insight.rule_id}>{insight.status}</li>
                  ))}
                </ul>
              </details>
            </motion.li>
          ))}
        </ul>
      )}
    </section>
  )
}
