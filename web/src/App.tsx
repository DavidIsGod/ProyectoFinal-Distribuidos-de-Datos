import { Footer, Header } from './components/Chrome'
import { Hero } from './components/Hero'
import { Recomendador } from './components/Recomendador'
import { Reglas } from './components/Reglas'
import { Segmentos } from './components/Segmentos'
import { Tendencias } from './components/Tendencias'
import { useDataset } from './lib/data'

export default function App() {
  const { data, error } = useDataset()

  return (
    <>
      <Header />
      {data ? (
        <main>
          <Hero s={data.summary} />
          <Tendencias daily={data.daily} dow={data.dow} categories={data.categories} />
          <Segmentos clusters={data.clusters} scatter={data.scatter} summary={data.summary} />
          <Recomendador productRecs={data.productRecs} customerRecs={data.customerRecs} />
          <Reglas rules={data.rules} />
        </main>
      ) : (
        <main className="grid min-h-svh place-items-center font-mono text-sm text-dim">{error ?? 'Cargando resultados del pipeline…'}</main>
      )}
      <Footer />
    </>
  )
}
