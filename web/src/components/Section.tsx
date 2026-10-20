import { motion } from 'motion/react'

export function Section({ id, title, lede, children }: { id: string; title: string; lede: string; children: React.ReactNode }) {
  return (
    <section id={id} className="scroll-mt-20 px-5 py-24 md:px-10">
      <div className="mx-auto max-w-7xl">
        <motion.header
          initial={{ opacity: 0, y: 18 }}
          whileInView={{ opacity: 1, y: 0 }}
          viewport={{ once: true, margin: '-80px' }}
          transition={{ duration: 0.7, ease: [0.16, 1, 0.3, 1] }}
          className="mb-12 max-w-3xl"
        >
          <h2 className="font-serif text-4xl font-semibold tracking-tight md:text-6xl">{title}</h2>
          <p className="mt-4 text-lg leading-relaxed text-dim">{lede}</p>
        </motion.header>
        {children}
      </div>
    </section>
  )
}

export function Panel({ title, note, children, className = '' }: { title: string; note?: string; children: React.ReactNode; className?: string }) {
  return (
    <div className={`rounded-2xl border border-line bg-panel p-5 md:p-6 ${className}`}>
      <div className="mb-5 flex flex-wrap items-baseline justify-between gap-2">
        <h3 className="font-medium">{title}</h3>
        {note && <p className="font-mono text-xs text-faint">{note}</p>}
      </div>
      {children}
    </div>
  )
}

export function TooltipBox({ title, rows }: { title: string; rows: [string, string, string?][] }) {
  return (
    <div className="rounded-lg border border-line bg-bg/95 px-3 py-2 text-xs shadow-xl backdrop-blur">
      <p className="mb-1 font-medium text-ink">{title}</p>
      {rows.map(([k, v, color]) => (
        <p key={k} className="flex items-center gap-2 text-dim">
          {color && <span className="size-2 rounded-full" style={{ background: color }} />}
          {k} <span className="ml-auto pl-4 font-mono text-ink tabular-nums">{v}</span>
        </p>
      ))}
    </div>
  )
}
