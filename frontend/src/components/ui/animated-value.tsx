import { useEffect, useRef, useState } from 'react'
import { animate, useReducedMotion } from 'framer-motion'

export function AnimatedValue({ value, unit }: { value: number; unit: string }) {
  const reduced = useReducedMotion()
  const [current, setCurrent] = useState(0)
  const lastRendered = useRef(0)
  const formatter = new Intl.NumberFormat('en', { maximumFractionDigits: Math.min(String(value).split('.')[1]?.length ?? 0, 6) })
  const exact = `${value} ${unit}`

  useEffect(() => {
    if (reduced) {
      lastRendered.current = value
      return
    }
    const animation = animate(lastRendered.current, value, {
      duration: 0.36,
      ease: 'easeOut',
      onUpdate: next => {
        lastRendered.current = next
        setCurrent(next)
      },
    })
    return () => animation.stop()
  }, [value, reduced])

  return (
    <>
      <span className="sr-only">{exact}</span>
      <span aria-hidden="true">{current === value || reduced ? value : formatter.format(current)} {unit}</span>
    </>
  )
}

