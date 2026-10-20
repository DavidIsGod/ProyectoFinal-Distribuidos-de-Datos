import { useEffect, useState } from 'react'

// Datos reales del pipeline PySpark (output/latest), compactados por scripts/build_data.py.

export type Summary = {
  kpis: { total_units: number; n_transactions: number; n_customers: number; n_products: number }
  quality: { input_rows: number; valid_rows: number; discarded_rows: number }
  run: string
  clustering: { best_k: number; best_silhouette: number; silhouette_by_k: Record<string, number>; cluster_sizes: Record<string, number>; cluster_labels: Record<string, string>; features: string[] }
  recommender: { min_support: number; min_confidence: number; n_baskets: number; n_frequent_itemsets: number; n_rules: number }
}
export type Daily = { d: string; u: number; t: number }
export type Dow = { dow: number; u: number; t: number }
export type Category = { c: string; u: number; t: number; n: number }
export type Cluster = {
  cluster: number
  n_customers: number
  purchase_frequency: number
  total_units: number
  avg_units_per_transaction: number
  distinct_products: number
  units_per_active_day: number
  pct_customers: number
  label: string
}
export type Rule = { a: string; c: string; conf: number; lift: number; sup: number }
export type ProductRecs = Record<string, { p: string; conf: number; lift: number }[]>
export type CustomerRec = { id: string; tx: number; bought: string[]; recs: string[] }

export type Dataset = {
  summary: Summary
  daily: Daily[]
  dow: Dow[]
  categories: Category[]
  clusters: Cluster[]
  scatter: [number, number, number][]
  rules: Rule[]
  productRecs: ProductRecs
  customerRecs: CustomerRec[]
}

const FILES = {
  summary: 'summary.json',
  daily: 'daily.json',
  dow: 'dow.json',
  categories: 'categories.json',
  clusters: 'clusters.json',
  scatter: 'scatter.json',
  rules: 'rules.json',
  productRecs: 'product_recs.json',
  customerRecs: 'customer_recs.json',
} as const

export function useDataset() {
  const [data, setData] = useState<Dataset | null>(null)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    const base = `${import.meta.env.BASE_URL}data/`
    Promise.all(Object.entries(FILES).map(([k, f]) => fetch(base + f).then((r) => (r.ok ? r.json() : Promise.reject(new Error(f)))).then((v) => [k, v] as const)))
      .then((entries) => setData(Object.fromEntries(entries) as Dataset))
      .catch((e: Error) => setError(`No se pudo cargar ${e.message}`))
  }, [])

  return { data, error }
}

export const fmt = new Intl.NumberFormat('es-CO')
export const compact = new Intl.NumberFormat('es-CO', { notation: 'compact', maximumFractionDigits: 1 })
export const pretty = (s: string) => s.charAt(0) + s.slice(1).toLowerCase()
export const CLUSTER_COLOR = ['var(--color-c0)', 'var(--color-c1)', 'var(--color-c2)']
export const DOW = ['', 'Dom', 'Lun', 'Mar', 'Mié', 'Jue', 'Vie', 'Sáb']
export const PORTFOLIO_URL = import.meta.env.VITE_PORTFOLIO_URL ?? 'https://github.com/DavidIsGod'
export const REPO_URL = 'https://github.com/DavidIsGod/ProyectoFinal-Distribuidos-de-Datos'
