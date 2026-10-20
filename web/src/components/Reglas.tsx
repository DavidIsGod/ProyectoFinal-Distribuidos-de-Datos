import { useMemo, useState } from 'react'
import { fmt, pretty, type Rule } from '../lib/data'
import { Section } from './Section'

type SortKey = 'lift' | 'conf' | 'sup'

export function Reglas({ rules }: { rules: Rule[] }) {
  const [q, setQ] = useState('')
  const [minLift, setMinLift] = useState(1.5)
  const [sort, setSort] = useState<SortKey>('lift')

  const filtered = useMemo(() => {
    const needle = q.trim().toUpperCase()
    return rules
      .filter((r) => r.lift >= minLift && (!needle || r.a.includes(needle) || r.c.includes(needle)))
      .sort((a, b) => b[sort] - a[sort])
  }, [rules, q, minLift, sort])

  return (
    <Section id="reglas" title="Las 843 reglas" lede="Explora todas las reglas generadas: filtra por producto, exige un lift mínimo y ordena por la métrica que quieras.">
      <div className="flex flex-col gap-4 md:flex-row md:items-end">
        <label className="flex-1 text-sm text-dim">
          Buscar producto
          <input
            value={q}
            onChange={(e) => setQ(e.target.value)}
            placeholder="huevos, leche, arepas…"
            className="mt-2 block w-full rounded-xl border border-line bg-panel px-4 py-3 text-ink outline-none placeholder:text-faint focus:border-accent"
          />
        </label>
        <label className="text-sm text-dim md:w-64">
          Lift mínimo: <span className="font-mono text-ink">{minLift.toFixed(1)}</span>
          <input type="range" min={1} max={4} step={0.1} value={minLift} onChange={(e) => setMinLift(Number(e.target.value))} className="mt-3 block w-full" />
        </label>
      </div>

      <div className="mt-6 overflow-hidden rounded-2xl border border-line">
        <div className="max-h-[32rem] overflow-auto">
          <table className="w-full text-left text-sm">
            <thead className="sticky top-0 bg-panel text-xs text-dim">
              <tr>
                <th className="px-4 py-3 font-normal">Si lleva…</th>
                <th className="px-4 py-3 font-normal">…también lleva</th>
                {(['conf', 'lift', 'sup'] as SortKey[]).map((k) => (
                  <th key={k} className="px-4 py-3 text-right font-normal">
                    <button onClick={() => setSort(k)} className={`font-mono ${sort === k ? 'text-accent' : 'hover:text-ink'}`} aria-pressed={sort === k}>
                      {k === 'conf' ? 'confianza' : k === 'sup' ? 'soporte' : 'lift'} {sort === k ? '↓' : ''}
                    </button>
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {filtered.slice(0, 150).map((r) => (
                <tr key={r.a + r.c} className="border-t border-line transition-colors hover:bg-panel">
                  <td className="px-4 py-2.5">{r.a.split(', ').map(pretty).join(' + ')}</td>
                  <td className="px-4 py-2.5 font-medium">{pretty(r.c)}</td>
                  <td className="px-4 py-2.5 text-right font-mono tabular-nums">{(r.conf * 100).toFixed(1)}%</td>
                  <td className="px-4 py-2.5 text-right font-mono text-accent tabular-nums">{r.lift.toFixed(2)}</td>
                  <td className="px-4 py-2.5 text-right font-mono text-dim tabular-nums">{(r.sup * 100).toFixed(1)}%</td>
                </tr>
              ))}
              {filtered.length === 0 && (
                <tr>
                  <td colSpan={5} className="px-4 py-10 text-center text-dim">
                    Ninguna regla cumple el filtro. Baja el lift mínimo o cambia la búsqueda.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </div>
      <p className="mt-3 font-mono text-xs text-faint">
        {fmt.format(filtered.length)} reglas{filtered.length > 150 ? ' · mostrando 150' : ''}
      </p>
    </Section>
  )
}
