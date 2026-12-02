import type { Variants } from 'framer-motion'

export const stagger: Variants = {
  hidden: {},
  visible: { transition: { staggerChildren: 0.065 } },
}

export const rise: Variants = {
  hidden: { opacity: 0, y: 10 },
  visible: { opacity: 1, y: 0, transition: { duration: 0.32, ease: 'easeOut' } },
}

export const reveal = {
  initial: 'hidden',
  whileInView: 'visible',
  viewport: { once: true, amount: 'some' },
} as const
