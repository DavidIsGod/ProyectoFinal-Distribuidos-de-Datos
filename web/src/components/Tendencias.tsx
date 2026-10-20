import { Area, AreaChart, Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { compact, DOW, fmt, pretty, type Category, type Daily, type Dow } from '../lib/data'
import { Panel, Section, TooltipBox } from './Section'

const AXIS = { stroke: 'var(--color-faint)', fontSize: 11, tickLine: false, axisLine: false } as const
const month = new Intl.DateTimeFormat('es-CO', { month: 'short' })
const day = new Intl.DateTimeFormat('es-CO', { weekday: 'long', day: 'numeric', month: 'long', year: 'numeric' })

export function Tendencias({ daily, dow, categories }: { daily: Daily[]; dow: Dow[]; categories: Category[] }) {
  const peak = daily.reduce((a, b) => (b.t > a.t ? b : a))
  const avg = Math.round(daily.reduce((a, b) => a + b.t, 0) / daily.length)
  const dowSorted = [2, 3, 4, 5, 6, 7, 1].map((d) => dow.find((x) => x.dow === d)!).filter(Boolean)
  const topCats = categories.slice(0, 12)
  const monthTicks = daily.filter((x, i) => i === 0 || x.d.slice(0, 7) !== daily[i - 1].d.slice(0, 7)).map((x) => x.d)

  return (
    <Section id="tendencias" title="Cuándo y qué se compra" lede={`En promedio ${fmt.format(avg)} canastas al día. El pico fue el ${day.format(new Date(peak.d + 'T12:00'))}, con ${fmt.format(peak.t)} transacciones.`}>
      <div className="grid gap-4 lg:grid-cols-3">
        <Panel title="Canastas por día" note="ene – jun 2013" className="lg:col-span-2">
          <div className="h-72">
            <ResponsiveContainer>
              <AreaChart data={daily} margin={{ top: 8, right: 8, left: -8, bottom: 0 }}>
                <defs>
                  <linearGradient id="gArea" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="0%" stopColor="var(--color-accent)" stopOpacity={0.35} />
                    <stop offset="100%" stopColor="var(--color-accent)" stopOpacity={0} />
                  </linearGradient>
                </defs>
                <CartesianGrid vertical={false} stroke="var(--color-line)" />
                <XAxis dataKey="d" {...AXIS} ticks={monthTicks} tickFormatter={(d: string) => month.format(new Date(d + 'T12:00'))} />
                <YAxis {...AXIS} tickFormatter={(v: number) => compact.format(v)} width={48} />
                <Tooltip
                  cursor={{ stroke: 'var(--color-dim)', strokeWidth: 1 }}
                  content={({ active, payload }) =>
                    active && payload?.[0] ? (
                      <TooltipBox title={day.format(new Date(payload[0].payload.d + 'T12:00'))} rows={[['Canastas', fmt.format(payload[0].payload.t), 'var(--color-accent)'], ['Unidades', fmt.format(payload[0].payload.u)]]} />
                    ) : null
                  }
                />
                <Area type="monotone" dataKey="t" stroke="var(--color-accent)" strokeWidth={2} fill="url(#gArea)" activeDot={{ r: 5, stroke: 'var(--color-panel)', strokeWidth: 2 }} />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </Panel>

        <Panel title="Canastas por día de la semana">
          <div className="h-72">
            <ResponsiveContainer>
              <BarChart data={dowSorted} margin={{ top: 8, right: 0, left: -8, bottom: 0 }}>
                <CartesianGrid vertical={false} stroke="var(--color-line)" />
                <XAxis dataKey="dow" {...AXIS} tickFormatter={(d: number) => DOW[d]} />
                <YAxis {...AXIS} tickFormatter={(v: number) => compact.format(v)} width={48} />
                <Tooltip
                  cursor={{ fill: 'var(--color-line)', opacity: 0.5 }}
                  content={({ active, payload }) =>
                    active && payload?.[0] ? <TooltipBox title={DOW[payload[0].payload.dow]} rows={[['Canastas', fmt.format(payload[0].payload.t), 'var(--color-accent)']]} /> : null
                  }
                />
                <Bar dataKey="t" fill="var(--color-accent)" radius={[4, 4, 0, 0]} maxBarSize={28} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </Panel>

        <Panel title="Categorías más vendidas" note="unidades" className="lg:col-span-3">
          <ol className="grid gap-x-10 gap-y-3 md:grid-cols-2">
            {topCats.map((c, i) => (
              <li key={c.c} className="group grid grid-cols-[1.5rem_1fr_auto] items-center gap-3 text-sm">
                <span className="font-mono text-xs text-faint">{String(i + 1).padStart(2, '0')}</span>
                <div>
                  <p className="truncate">{pretty(c.c)}</p>
                  <div className="mt-1.5 h-1.5 overflow-hidden rounded-full bg-line">
                    <div className="h-full rounded-full bg-accent transition-[width] duration-700" style={{ width: `${(c.u / topCats[0].u) * 100}%` }} />
                  </div>
                </div>
                <span className="font-mono text-xs text-dim tabular-nums" title={`${fmt.format(c.n)} clientes`}>
                  {compact.format(c.u)}
                </span>
              </li>
            ))}
          </ol>
        </Panel>
      </div>
    </Section>
  )
}
