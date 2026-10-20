import { AnimatePresence, motion } from 'motion/react'
import { useMemo, useState } from 'react'
import { pretty, type CustomerRec, type ProductRecs } from '../lib/data'
import { Panel, Section } from './Section'

export function Recomendador({ productRecs, customerRecs }: { productRecs: ProductRecs; customerRecs: CustomerRec[] }) {
  const products = useMemo(() => Object.keys(productRecs).sort(), [productRecs])
  const [product, setProduct] = useState(products.includes('AREPAS') ? 'AREPAS' : products[0])
  const [customer, setCustomer] = useState(customerRecs[0]?.id)
  const recs = (productRecs[product] ?? []).slice(0, 6)
  const cust = customerRecs.find((c) => c.id === customer)
  const maxLift = Math.max(...recs.map((r) => r.lift), 1)

  return (
    <Section id="recomendador" title="Si lleva esto, ofrécele aquello" lede="FP-Growth encuentra combinaciones frecuentes en 1,1 M de canastas. El lift indica cuántas veces más probable es la compra conjunta frente al azar.">
      <div className="grid gap-4 lg:grid-cols-2">
        <Panel title="Por producto" note={`${products.length} productos con reglas`}>
          <label className="block text-sm text-dim" htmlFor="prod">
            El cliente lleva…
          </label>
          <select
            id="prod"
            value={product}
            onChange={(e) => setProduct(e.target.value)}
            className="mt-2 w-full rounded-xl border border-line bg-bg px-4 py-3 text-ink outline-none focus:border-accent"
          >
            {products.map((p) => (
              <option key={p} value={p}>
                {pretty(p)}
              </option>
            ))}
          </select>

          <ul className="mt-6 space-y-2">
            <AnimatePresence mode="popLayout">
              {recs.map((r, i) => (
                <motion.li
                  key={product + r.p}
                  layout
                  initial={{ opacity: 0, x: -12 }}
                  animate={{ opacity: 1, x: 0 }}
                  exit={{ opacity: 0 }}
                  transition={{ delay: i * 0.05, duration: 0.35 }}
                  className="rounded-xl border border-line bg-bg/50 p-4"
                >
                  <div className="flex items-baseline justify-between gap-4">
                    <p className="font-medium">{pretty(r.p)}</p>
                    <p className="font-mono text-xs text-dim">
                      conf <span className="text-ink">{(r.conf * 100).toFixed(0)}%</span> · lift <span className="text-accent">{r.lift.toFixed(2)}</span>
                    </p>
                  </div>
                  <div className="mt-2 h-1 overflow-hidden rounded-full bg-line">
                    <motion.div className="h-full rounded-full bg-accent" initial={{ width: 0 }} animate={{ width: `${(r.lift / maxLift) * 100}%` }} transition={{ duration: 0.8, delay: 0.1 + i * 0.05 }} />
                  </div>
                </motion.li>
              ))}
            </AnimatePresence>
          </ul>
        </Panel>

        <Panel title="Por cliente" note="clientes del top-1.000 con recomendaciones">
          <label className="block text-sm text-dim" htmlFor="cust">
            Cliente
          </label>
          <select
            id="cust"
            value={customer}
            onChange={(e) => setCustomer(e.target.value)}
            className="mt-2 w-full rounded-xl border border-line bg-bg px-4 py-3 font-mono text-ink outline-none focus:border-accent"
          >
            {customerRecs.map((c) => (
              <option key={c.id} value={c.id}>
                #{c.id} · {c.tx} compras
              </option>
            ))}
          </select>

          {cust && (
            <AnimatePresence mode="wait">
              <motion.div key={cust.id} initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0 }} transition={{ duration: 0.35 }}>
                <p className="mt-6 text-xs text-faint">Ya compra</p>
                <ul className="mt-2 flex flex-wrap gap-1.5">
                  {cust.bought.map((b) => (
                    <li key={b} className="rounded-full border border-line px-2.5 py-1 text-xs text-dim">
                      {pretty(b)}
                    </li>
                  ))}
                </ul>
                <p className="mt-6 text-xs text-faint">Le recomendamos</p>
                <ul className="mt-2 flex flex-wrap gap-2">
                  {cust.recs.map((r, i) => (
                    <motion.li
                      key={r}
                      initial={{ opacity: 0, scale: 0.85 }}
                      animate={{ opacity: 1, scale: 1 }}
                      transition={{ delay: 0.15 + i * 0.06, type: 'spring', stiffness: 300, damping: 20 }}
                      className="rounded-full bg-accent px-3 py-1.5 text-sm font-medium text-bg"
                    >
                      {pretty(r)}
                    </motion.li>
                  ))}
                </ul>
              </motion.div>
            </AnimatePresence>
          )}
        </Panel>
      </div>
    </Section>
  )
}
