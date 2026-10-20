import { CartesianGrid, ResponsiveContainer, Scatter, ScatterChart, Tooltip, XAxis, YAxis } from 'recharts'
import { CLUSTER_COLOR, fmt, type Cluster, type Summary } from '../lib/data'
import { Panel, Section, TooltipBox } from './Section'

const AXIS = { stroke: 'var(--color-faint)', fontSize: 11, tickLine: false, axisLine: false } as const

export function Segmentos({ clusters, scatter, summary }: { clusters: Cluster[]; scatter: [number, number, number][]; summary: Summary }) {
  const byCluster = [0, 1, 2].map((c) => scatter.filter((p) => p[2] === c).map(([x, y]) => ({ x, y, c })))
  const ordered = [...clusters].sort((a, b) => b.total_units - a.total_units)
  const sil = Object.entries(summary.clustering.silhouette_by_k)

  return (
    <Section
      id="segmentos"
      title="Tres tipos de cliente"
      lede={`K-Means sobre seis variables de comportamiento, escaladas. Se probaron K = ${sil.map(([k]) => k).join(', ')} y ganó K = ${summary.clustering.best_k} con silueta ${summary.clustering.best_silhouette.toFixed(2)}.`}
    >
      <div className="grid gap-4 lg:grid-cols-[1.4fr_1fr]">
        <Panel title="Clientes proyectados con PCA" note="muestra de 1.800">
          <Legend clusters={clusters} />
          <div className="mt-3 h-80">
            <ResponsiveContainer>
              <ScatterChart margin={{ top: 8, right: 8, left: -16, bottom: 0 }}>
                <CartesianGrid stroke="var(--color-line)" />
                <XAxis type="number" dataKey="x" name="PC1" {...AXIS} domain={['auto', 'auto']} tickFormatter={(v: number) => v.toFixed(0)} />
                <YAxis type="number" dataKey="y" name="PC2" {...AXIS} domain={['auto', 'auto']} tickFormatter={(v: number) => v.toFixed(0)} />
                <Tooltip
                  cursor={false}
                  content={({ active, payload }) => {
                    const p = payload?.[0]?.payload as { x: number; y: number; c: number } | undefined
                    if (!active || !p) return null
                    const cl = clusters.find((c) => c.cluster === p.c)!
                    return <TooltipBox title={cl.label} rows={[['PC1', p.x.toFixed(2), CLUSTER_COLOR[p.c]], ['PC2', p.y.toFixed(2)]]} />
                  }}
                />
                {byCluster.map((pts, c) => (
                  <Scatter key={c} data={pts} fill={CLUSTER_COLOR[c]} fillOpacity={0.7} shape={(props: { cx?: number; cy?: number; fill?: string }) => <circle cx={props.cx} cy={props.cy} r={2.6} fill={props.fill} stroke="var(--color-panel)" strokeWidth={0.6} />} />
                ))}
              </ScatterChart>
            </ResponsiveContainer>
          </div>
        </Panel>

        <div className="grid gap-4">
          {ordered.map((c) => (
            <article key={c.cluster} className="rounded-2xl border border-line bg-panel p-5">
              <div className="flex items-center gap-2">
                <span className="size-2.5 rounded-full" style={{ background: CLUSTER_COLOR[c.cluster] }} />
                <h3 className="font-medium">{c.label}</h3>
                <span className="ml-auto font-mono text-xs text-dim">{c.pct_customers}%</span>
              </div>
              <div className="mt-3 h-1.5 overflow-hidden rounded-full bg-line">
                <div className="h-full rounded-full" style={{ width: `${c.pct_customers}%`, background: CLUSTER_COLOR[c.cluster] }} />
              </div>
              <dl className="mt-4 grid grid-cols-3 gap-3 text-sm">
                <Stat k="Compras" v={c.purchase_frequency.toFixed(1)} />
                <Stat k="Unidades" v={fmt.format(Math.round(c.total_units))} />
                <Stat k="Productos" v={c.distinct_products.toFixed(0)} />
              </dl>
            </article>
          ))}
          <Panel title="Silueta por K">
            <ul className="space-y-2 font-mono text-xs">
              {sil.map(([k, v]) => (
                <li key={k} className="grid grid-cols-[2.5rem_1fr_3rem] items-center gap-3">
                  <span className="text-dim">K={k}</span>
                  <div className="h-1.5 overflow-hidden rounded-full bg-line">
                    <div className={`h-full rounded-full ${Number(k) === summary.clustering.best_k ? 'bg-accent' : 'bg-faint'}`} style={{ width: `${v * 100}%` }} />
                  </div>
                  <span className="text-right tabular-nums">{v.toFixed(3)}</span>
                </li>
              ))}
            </ul>
          </Panel>
        </div>
      </div>
    </Section>
  )
}

function Legend({ clusters }: { clusters: Cluster[] }) {
  return (
    <ul className="flex flex-wrap gap-x-5 gap-y-1 text-xs text-dim">
      {[...clusters].sort((a, b) => a.cluster - b.cluster).map((c) => (
        <li key={c.cluster} className="flex items-center gap-1.5">
          <span className="size-2 rounded-full" style={{ background: CLUSTER_COLOR[c.cluster] }} />
          {c.label} · {fmt.format(c.n_customers)}
        </li>
      ))}
    </ul>
  )
}

function Stat({ k, v }: { k: string; v: string }) {
  return (
    <div>
      <dt className="text-xs text-faint">{k}</dt>
      <dd className="font-mono tabular-nums">{v}</dd>
    </div>
  )
}
