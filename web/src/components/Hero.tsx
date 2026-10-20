import { motion } from 'motion/react'
import { compact, fmt, type Summary } from '../lib/data'

export function Hero({ s }: { s: Summary }) {
  const tiles = [
    { v: compact.format(s.kpis.total_units), l: 'unidades vendidas' },
    { v: compact.format(s.kpis.n_transactions), l: 'canastas (transacciones)' },
    { v: compact.format(s.kpis.n_customers), l: 'clientes' },
    { v: fmt.format(s.recommender.n_rules), l: 'reglas de asociación' },
  ]
  return (
    <section className="relative isolate overflow-hidden px-5 pt-36 pb-20 md:px-10">
      <BasketField />
      <div className="mx-auto max-w-7xl">
        <motion.h1
          initial={{ opacity: 0, y: 24 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 1, ease: [0.16, 1, 0.3, 1] }}
          className="max-w-5xl font-serif text-[clamp(2.8rem,7vw,6.5rem)] leading-[0.95] font-semibold tracking-[-0.03em]"
        >
          10,6 millones de compras, <em className="font-normal text-accent">leídas en paralelo.</em>
        </motion.h1>
        <motion.p initial={{ opacity: 0 }} animate={{ opacity: 1 }} transition={{ delay: 0.4 }} className="mt-8 max-w-2xl text-lg leading-relaxed text-dim">
          Un pipeline batch en PySpark limpia el histórico de un supermercado, segmenta a sus {fmt.format(s.kpis.n_customers)} clientes con K-Means y
          descubre qué productos viajan juntos con FP-Growth. Todo lo que ves abajo son los resultados reales de esa corrida.
        </motion.p>

        <dl className="mt-14 grid grid-cols-2 gap-px overflow-hidden rounded-2xl border border-line bg-line md:grid-cols-4">
          {tiles.map((t, i) => (
            <motion.div
              key={t.l}
              initial={{ opacity: 0, y: 12 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: 0.5 + i * 0.08 }}
              className="bg-panel p-5 md:p-6"
            >
              <dd className="font-serif text-4xl font-semibold tracking-tight md:text-5xl">{t.v}</dd>
              <dt className="mt-1 text-sm text-dim">{t.l}</dt>
            </motion.div>
          ))}
        </dl>
        <p className="mt-4 font-mono text-xs text-faint">
          {fmt.format(s.quality.valid_rows)} filas válidas · {fmt.format(s.quality.discarded_rows)} descartadas · corrida {s.run}
        </p>
      </div>
    </section>
  )
}

// Fondo: puntos (canastas) que caen y se agrupan en tres segmentos.
function BasketField() {
  const dots = Array.from({ length: 42 }, (_, i) => i)
  return (
    <div aria-hidden className="absolute inset-0 -z-10 overflow-hidden opacity-60 [mask-image:radial-gradient(ellipse_at_70%_30%,black,transparent_70%)]">
      {dots.map((i) => {
        const cluster = i % 3
        const x = 55 + cluster * 14 + ((i * 37) % 11) - 5
        return (
          <motion.span
            key={i}
            className="absolute size-1.5 rounded-full"
            style={{ left: `${x}%`, background: `var(--color-c${cluster})` }}
            initial={{ top: '-5%', opacity: 0 }}
            animate={{ top: ['-5%', `${30 + ((i * 53) % 40)}%`], opacity: [0, 1, 1, 0] }}
            transition={{ duration: 6 + (i % 5), delay: (i * 0.37) % 6, repeat: Infinity, ease: 'easeOut' }}
          />
        )
      })}
    </div>
  )
}
