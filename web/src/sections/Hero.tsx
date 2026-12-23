import type { ReactNode } from 'react'
import { motion, useReducedMotion } from 'motion/react'
import { ServiceMap } from '../map/ServiceMap'

const ease = [0.2, 0.7, 0.2, 1] as const

// Under reduced motion these render their final state with no `initial`, so no inline opacity: 0.
function Word({ delay, children }: { delay: number; children: ReactNode }) {
  const reduce = useReducedMotion()
  if (reduce) return <span className="w">{children}</span>
  return (
    <motion.span
      className="w"
      initial={{ opacity: 0, y: '0.35em', filter: 'blur(6px)' }}
      animate={{ opacity: 1, y: 0, filter: 'blur(0px)' }}
      transition={{ duration: 1, delay, ease }}
    >
      {children}
    </motion.span>
  )
}

function Fade({ tag, className, delay, children }: { tag: 'p' | 'div'; className: string; delay: number; children: ReactNode }) {
  const reduce = useReducedMotion()
  if (reduce) return tag === 'p' ? <p className={className}>{children}</p> : <div className={className}>{children}</div>
  const M = motion[tag]
  return (
    <M className={className} initial={{ opacity: 0 }} animate={{ opacity: 1 }} transition={{ duration: 1, delay }}>
      {children}
    </M>
  )
}

export function Hero() {
  return (
    <section className="hero">
      <div className="hero-map" aria-hidden="true">
        <ServiceMap variant="hero" />
      </div>
      <div className="hero-copy wrap">
        <h1>
          <Word delay={0.1}>Something</Word> <Word delay={0.2}>broke.</Word>
          <br />
          <em>
            <Word delay={0.45}>Which</Word> <Word delay={0.55}>service?</Word>
          </em>
        </h1>
        <Fade tag="p" className="sub" delay={0.9}>
          RootCause gives an AI agent the metrics, traces and logs of a recorded outage and asks what caused it. Every answer is
          checked against the truth, next to a simple rule.
        </Fade>
        <Fade tag="div" className="ctas" delay={1.1}>
          <a className="btn solid" href="#story">Watch an investigation</a>
          <a className="btn" href="#results">See the results</a>
        </Fade>
      </div>
    </section>
  )
}
