import { Link } from 'react-router-dom'
import { ArrowDown, ArrowRight, Compass, MoveUpRight } from 'lucide-react'
import { MotionConfig, motion, useReducedMotion } from 'framer-motion'
import { Brand, Navigation } from '@/components/landing/Navigation'
import { DashboardPreview } from '@/components/landing/DashboardPreview'
import { BackendConnection } from '@/components/landing/BackendConnection'
import { indicators, features, steps } from '@/components/landing/content'
import { useWorkspaceTheme } from '@/workspace/theme'
import { reveal, rise, stagger } from '@/components/landing/animation'

export function App() {
  const { theme, toggleTheme } = useWorkspaceTheme()
  const reducedMotion = useReducedMotion()
  const scrollReveal = reducedMotion ? {} : reveal

  return (
    <MotionConfig reducedMotion="user">
      <a href="#main" className="skip-link">Skip to content</a>
      <div id="top">
        <Navigation theme={theme} onToggleTheme={toggleTheme} />
        <main id="main" tabIndex={-1}>
          <section className="hero" aria-labelledby="hero-title">
            <motion.div
              className="wrap hero-layout"
              variants={stagger}
              initial={reducedMotion ? false : 'hidden'}
              animate="visible"
            >
              <motion.div className="hero-copy" variants={stagger}>
                <motion.p className="hero-kicker" variants={rise}>
                  <Compass size={16} aria-hidden="true" /> Environmental scenario simulator
                </motion.p>
                <motion.h1 id="hero-title" variants={rise}>
                  Explore the future of <span>our environment.</span>
                </motion.h1>
                <motion.p className="hero-tagline" variants={rise}>
                  Explore today’s choices. Understand tomorrow’s environment.
                </motion.p>
                <motion.div className="actions" variants={rise}>
                  <Link className="action action-primary" to="/app/simulator">Start Simulation <ArrowRight size={19} aria-hidden="true" /></Link>
                  <Link className="action action-glass" to="/app/dashboard">Explore Dashboard <MoveUpRight size={16} aria-hidden="true" /></Link>
                </motion.div>
              </motion.div>
              <DashboardPreview />
            </motion.div>
          </section>

          <motion.section id="indicators" className="wrap section-space" aria-labelledby="indicators-title"
            variants={stagger} {...scrollReveal}>
            <motion.div className="section-heading" variants={rise}>
              <p className="eyebrow">What you can explore</p>
              <h2 id="indicators-title">Environmental indicators</h2>
              <p>Four ways to look at how environmental conditions could change.</p>
            </motion.div>
            <div className="indicator-grid">
              {indicators.map(({ name, icon: Icon, tone, description }) => (
                <motion.article key={name} className="indicator-card" variants={rise}>
                  <span className={`indicator-icon ${tone}`}><Icon size={23} aria-hidden="true" /></span>
                  <h3>{name}</h3>
                  <p>{description}</p>
                </motion.article>
              ))}
            </div>
          </motion.section>

          <section id="features" className="feature-band" aria-labelledby="features-title">
            <motion.div className="wrap section-space features-layout" variants={stagger} {...scrollReveal}>
              <motion.div className="section-heading" variants={rise}>
                <p className="eyebrow">The EcoSim approach</p>
                <h2 id="features-title">A clearer way to ask “what if?”</h2>
                <p>EcoSim is designed for learning and discussion. Follow the question from its starting conditions to the assumptions that shape a scenario.</p>
              </motion.div>
              <div>
                {features.map(({ title, description, icon: Icon }) => (
                  <motion.article key={title} className="feature-row" variants={rise}>
                    <span className="indicator-icon green"><Icon size={22} aria-hidden="true" /></span>
                    <div><h3>{title}</h3><p>{description}</p></div>
                  </motion.article>
                ))}
              </div>
            </motion.div>
          </section>

          <motion.section id="how-it-works" className="wrap section-space" aria-labelledby="steps-title"
            variants={stagger} {...scrollReveal}>
            <motion.div className="section-heading" variants={rise}>
              <p className="eyebrow">Scenario workflow</p>
              <h2 id="steps-title">How it works</h2>
            </motion.div>
            <ol className="step-grid">
              {steps.map(({ title, description }, index) => (
                <motion.li key={title} variants={rise}>
                  <span className="step-number" aria-hidden="true">{index + 1}</span>
                  <h3>{title}</h3><p>{description}</p>
                </motion.li>
              ))}
            </ol>
            <motion.div id="start" tabIndex={-1} className="start-panel" variants={rise}>
              <div>
                <h3>Start with a question</h3>
                <p>Pick an indicator to learn what it measures, or open the simulator to run a what-if scenario.</p>
              </div>
              <div className="start-actions">
                <a className="action action-glass" href="#dashboard">Choose an indicator</a>
                <Link className="action action-primary" to="/app/simulator">Open simulator page <ArrowRight size={18} aria-hidden="true" /></Link>
              </div>
            </motion.div>
          </motion.section>
        </main>

        <footer className="site-footer">
          <div className="wrap footer-top">
            <div><Brand /><p>Explore today’s choices. Understand tomorrow’s environment.</p></div>
            <a className="back-top" href="#top">Back to top <ArrowDown className="rotate-180" size={16} aria-hidden="true" /></a>
          </div>
          <BackendConnection />
        </footer>
      </div>
    </MotionConfig>
  )
}
