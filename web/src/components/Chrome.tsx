import { motion, useScroll, useSpring } from 'motion/react'
import { PORTFOLIO_URL, REPO_URL } from '../lib/data'

const LINKS = [
  ['tendencias', 'Tendencias'],
  ['segmentos', 'Segmentos'],
  ['recomendador', 'Recomendador'],
  ['reglas', 'Reglas'],
]

export function Header() {
  const { scrollYProgress } = useScroll()
  const x = useSpring(scrollYProgress, { stiffness: 120, damping: 30 })
  return (
    <header className="fixed inset-x-0 top-0 z-40 border-b border-line/60 bg-bg/75 backdrop-blur-xl">
      <div className="mx-auto flex max-w-7xl items-center justify-between gap-6 px-5 py-4 md:px-10">
        <a href={PORTFOLIO_URL} className="text-sm text-dim transition-colors hover:text-ink">
          ← David Troya
        </a>
        <nav className="hidden gap-6 text-sm text-dim md:flex">
          {LINKS.map(([id, l]) => (
            <a key={id} href={`#${id}`} className="transition-colors hover:text-ink">
              {l}
            </a>
          ))}
        </nav>
        <a href={REPO_URL} target="_blank" rel="noreferrer" className="rounded-full border border-line px-4 py-1.5 text-sm transition-colors hover:border-accent">
          Código ↗
        </a>
      </div>
      <motion.div style={{ scaleX: x }} className="h-px origin-left bg-accent" />
    </header>
  )
}

const PIPE = ['CSV crudos · 10,6 M filas', 'PySpark · limpieza y calidad', 'KPIs + features', 'MLlib · K-Means / FP-Growth', 'Parquet · JSON', 'Este dashboard']

export function Footer() {
  return (
    <footer className="border-t border-line px-5 py-16 md:px-10">
      <div className="mx-auto max-w-7xl">
        <ol className="flex flex-wrap items-center gap-2 font-mono text-xs text-dim">
          {PIPE.map((p, i) => (
            <li key={p} className="flex items-center gap-2">
              <span className="rounded-full border border-line px-3 py-1.5">{p}</span>
              {i < PIPE.length - 1 && <span className="text-faint">→</span>}
            </li>
          ))}
        </ol>
        <div className="mt-10 flex flex-col justify-between gap-3 text-sm text-dim md:flex-row">
          <p>Proyecto final · Procesamiento Distribuido de Datos · Universidad Icesi</p>
          <p>
            Hecho por{' '}
            <a href={PORTFOLIO_URL} className="text-ink underline-offset-4 hover:underline">
              David Troya
            </a>
          </p>
        </div>
      </div>
    </footer>
  )
}
