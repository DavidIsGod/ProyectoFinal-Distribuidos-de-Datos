# Informe Técnico — Análisis y Modelado Analítico de Transacciones de Supermercado

**Curso:** Procesamiento Distribuido de Datos
**Entrega 3 (Junio 5 de 2026):** Código fuente ejecutable + Informe técnico
**Stack:** PySpark (procesamiento distribuido + MLlib) · Streamlit + Plotly (visualización)

---

## i. Descripción de los datos

### 1.1 Origen y estructura del dataset

El análisis se realiza sobre el dataset real de transacciones (`DataSet.zip`), que
viene en varios archivos delimitados por `|` y **sin encabezado**:

| Archivo | Contenido |
|---|---|
| `Products/Categories.csv` | Legenda de categorías: `código \| nombre` (50 categorías principales nombradas) |
| `Products/ProductCategory.csv` | Catálogo producto→categoría (espacio de códigos distinto; no referenciado por las transacciones) |
| `Transactions/NNN_Tran.csv` | Una **canasta por línea**: `fecha \| tienda \| cliente \| <códigos de categoría separados por espacio>` |

Cada línea de un archivo `*_Tran.csv` representa **un viaje de compra** (una canasta)
de un cliente, en una tienda y fecha, y el último campo lista las **categorías**
adquiridas. Hay 4 tiendas (`102, 103, 107, 110`).

**Decisión de modelado clave.** Las transacciones registran el detalle a nivel de
**categoría**, no de producto individual (el catálogo `ProductCategory.csv` usa un
espacio de códigos que no empata con las canastas y solo cubriría ~50 % de los
registros). Por lo tanto, la unidad de "ítem" comprado es la **categoría**:
`product_id = categoria`. De los 449 códigos de categoría observados en las canastas,
50 están nombrados en `Categories.csv` (cubren ~69 % del volumen) y el resto, de
cola larga, se etiqueta `CATEGORIA <código>`. Como no hay montos de pago, `quantity = 1`
por categoría presente en la canasta (indicador de presencia/volumen).

### 1.2 Verificación de la semántica de los campos

Antes de procesar se validó empíricamente que:
- El 3er campo es el **cliente** (clientes frecuentes aparecen hasta 163 veces, cada
  una en una fecha distinta; además los clientes se repiten entre tiendas).
- El 4º campo son **códigos de categoría** (la interpretación directa con
  `Categories.csv` da categorías coherentes —PANES, LECHE, VERDURAS, QUESO— que
  cubren el 69 % del volumen, mientras que el catálogo de productos solo cubre 50 %).

### 1.3 Volumetría (dataset estandarizado)

| Indicador | Valor |
|---|---|
| Filas (categoría-compras) | 10 591 793 |
| Filas válidas tras limpieza | 10 591 793 (0 % descartado) |
| Transacciones (canastas) | 1 108 987 |
| Clientes | 131 186 |
| Categorías distintas | 449 |
| Tiendas | 4 (102, 103, 107, 110) |
| Total de unidades (categoría-compras) | 10 591 793 |
| Tamaño medio de canasta | ≈ 9.5 categorías |
| Período | 2013-01-01 a 2013-06-30 (181 días) |

### 1.4 Calidad de los datos

El módulo `quality.py` aplica una limpieza **conservadora** (no imputa, solo descarta
y reporta): elimina duplicados exactos, cantidades nulas/≤0, fechas nulas y campos
obligatorios nulos. Para este dataset el reporte (`quality_report.json`) indica
**0 filas descartadas**, coherente con datos bien formados tras la estandarización.

---

## ii. Metodología de análisis

### 2.1 Arquitectura: batch analítico desacoplado

```
DataSet.zip (multi-archivo)
      │  src/prepare_dataset.py  (adaptador de ingesta, PySpark)
      ▼
Parquet estandarizado  (transaction_id│datetime│customer_id│product_id│category│quantity│store_id)
      │  Pipeline PySpark  (src/)
      ▼
output/latest/  (CSV · JSON · Parquet)  + copia histórica en output/runs/<timestamp>/
      │  lee
      ▼
Dashboard Streamlit  (app.py, 4 pestañas)
```

El **procesamiento** y la **visualización** están totalmente desacoplados: el
pipeline genera archivos y el dashboard solo los lee. Esto permite depurar, refrescar
resultados y conservar evidencia histórica reproducible de cada corrida.

### 2.2 Etapas del pipeline (`src/pipeline.py`)

1. **Ingesta/estandarización** (`prepare_dataset.py`): convierte el formato crudo
   multi-archivo (explota las canastas, mapea códigos de categoría a nombres) al
   esquema estándar en Parquet.
2. **Carga** (`data_loader.py`): lee CSV o Parquet estandarizado y verifica columnas.
3. **Validación/limpieza** (`quality.py`): descarta inválidos y genera el reporte.
4. **Métricas ejecutivas** (`metrics.py`): KPIs y datasets agregados para gráficas.
5. **Features por cliente** (`features.py`): tabla cliente × variables de comportamiento.
6. **Segmentación** (`clustering.py`): K-Means sobre features escaladas + PCA 2D.
7. **Recomendación** (`recommender.py`): reglas de asociación con FP-Growth.
8. **Persistencia y archivado** en `output/latest/` y `output/runs/<timestamp>/`.

### 2.3 Tecnologías y por qué

- **PySpark** (motor distribuido + **MLlib**): permite procesar los ~10.6 M de
  registros y escalar de `local[*]` a un clúster (Dataproc/YARN) sin reescribir la
  lógica. Para este volumen se configuró el heap del driver (`spark.driver.memory`,
  por defecto 8 GB, ajustable por variable de entorno).
- **Streamlit + Plotly**: dashboard web interactivo (cumple el requisito de no quedar
  en consola/notebook).
- **Parquet/CSV/JSON**: Parquet columnar para datos grandes con esquema preservado;
  CSV/JSON para tablas y resúmenes ligeros que el dashboard lee sin Spark activo.

### 2.4 Métricas relativas (sin precios)

Al no haber montos, los indicadores son de comportamiento: volumen (`total_units`),
frecuencia (`purchase_frequency` = nº de transacciones), tamaño de canasta
(`avg_units_per_transaction`), diversidad (`distinct_products`/`distinct_categories`),
actividad temporal (`active_days`, `days_since_first_purchase`) e intensidad
(`units_per_active_day`).

---

## iii. Principales hallazgos visuales

> Gráficas interactivas en el dashboard (`./run_app.sh` → http://localhost:8501).

### 3.1 Categorías líderes

Las categorías de mayor volumen son **alimentos básicos del hogar**:
PANES-TOSTADAS (300 526), LECHE LIQUIDA (290 313), VERDURAS DE FRUTOS (269 855),
CUIDADO DE LA ROPA (260 418), VERDURAS RAIZ/TUBÉRCULO (254 644) y QUESO (253 899). La
distribución tiene una cabeza clara de ~12 categorías y una **cola larga** de cientos
de categorías minoritarias (por eso el pie del dashboard agrupa el resto en "Otras").

### 3.2 Clientes

El cliente más activo (`336296`) registra **535 transacciones** y **356 categorías
distintas** en 6 meses — un perfil atípico (posible comprador institucional/mayorista),
muy por encima del resto del top-10 (130–163 transacciones). El boxplot por cliente
(pestaña *Visualizaciones*) muestra justamente esta cola de **clientes atípicos** de
alta intensidad.

### 3.3 Estacionalidad y series de tiempo

- **Serie diaria**: promedio de **≈ 6 127 transacciones/día**; el día pico fue
  **2013-06-15 (9 476 transacciones)**.
- **Patrón semanal claro**: la actividad es marcadamente mayor en **fin de semana**
  — sábado (189 015 tx) y domingo (191 406 tx) — frente a los días de entre semana
  (~137 000–159 000 tx). Es un patrón de compra de hogar típico, útil para planear
  personal y promociones de fin de semana.

### 3.4 Boxplot — distribución y outliers por cliente

La distribución de unidades/transacciones por cliente está fuertemente sesgada a la
derecha: la mayoría compra poco y un grupo reducido concentra mucha actividad, lo que
anticipa la segmentación.

**Detección de outliers (método IQR, umbral Q3 + 1.5·IQR sobre 131 186 clientes):**

| Métrica | Q1 | Q3 | Umbral outlier | Outliers | Máximo |
|---|---|---|---|---|---|
| Transacciones / cliente | 1 | 11 | > 26 | 9 407 (7.2 %) | 535 |
| Unidades totales / cliente | 7 | 95 | > 227 | 13 662 (10.4 %) | 2 860 |
| Categorías distintas / cliente | 6 | 45 | > 103 | 6 360 (4.8 %) | 356 |
| Tamaño medio de canasta | 3.3 | 10.5 | > 21 | 6 640 (5.1 %) | 98 |

El caso más extremo es el cliente `336296` (**535 transacciones, 2 860 unidades, 356
categorías**), muy por encima del siguiente (1 888 unidades): un perfil atípico
compatible con un comprador institucional/mayorista. **Estos outliers no son errores
de datos** (el reporte de calidad descarta 0 filas; no hay negativos ni nulos), sino
clientes reales muy activos; por eso se conservan en el análisis. La segmentación
K-Means (§4.1) los aísla precisamente en el grupo de *alto valor* (9.4 % de clientes).
En el dashboard se observan como la nube de puntos por encima del bigote superior del
boxplot (pestaña *Visualizaciones*, métrica "Unidades totales por cliente").

### 3.5 Heatmap — correlación entre variables de cliente

- `purchase_frequency` ↔ `active_days`: **1.00** — cada compra ocurre en un día
  distinto (no hay múltiples visitas el mismo día).
- `purchase_frequency` ↔ `total_units`: **0.84** y `total_units` ↔ `distinct_products`:
  **0.85** — comprar más seguido implica más volumen y mayor diversidad.
- `avg_units_per_transaction` ↔ `units_per_active_day`: **1.00**, pero el tamaño de
  canasta es **casi independiente de la frecuencia** (0.17): hay dos comportamientos
  distintos, "muchas visitas pequeñas" vs. "pocas visitas grandes".
- `distinct_products` ≡ `distinct_categories` (**1.00**): consecuencia directa de que
  el ítem se define a nivel de categoría.

---

## iv. Resultados del modelo de segmentación y recomendación

### 4.1 Segmentación de clientes (K-Means)

**Metodología.** Sobre `customer_features` se usan las variables `purchase_frequency`,
`total_units`, `avg_units_per_transaction`, `distinct_products`,
`distinct_categories` y `units_per_active_day`. El pipeline: (1) ensambla las
variables (`VectorAssembler`); (2) las **escala** (`StandardScaler`, media 0 / desv 1);
(3) entrena **K-Means** para K ∈ {3, 5, 8} y elige el mejor por **silueta**
(`ClusteringEvaluator`); (4) proyecta a 2D con **PCA** para visualizar.

**Selección de K.** Silueta: K=3 → **0.617**, K=5 → 0.564, K=8 → 0.586. Se eligió
**K = 3** (mayor silueta; 0.62 indica una separación **buena/clara** de los grupos).

**Perfil de los 3 segmentos** (valores promedio, escala original):

| Cluster | Clientes | % | Frecuencia | Unidades | Canasta media | Categorías distintas | Segmento |
|---|---|---|---|---|---|---|---|
| 2 | 12 506 | 9.5 % | **32.9** | **402.1** | 14.1 | **103.6** | **Alto valor (power buyers)** |
| 0 | 36 618 | 27.9 % | 10.5 | 112.6 | 13.9 | 50.4 | **Valor medio (regulares)** |
| 1 | 82 062 | 62.6 % | 3.8 | 17.5 | 4.5 | 12.4 | **Bajo valor (ocasionales)** |

**Interpretación:**

- **Alto valor (9.5 %):** ~33 compras y 402 unidades en 6 meses, recorriendo ~104
  categorías. Pocos clientes pero enorme peso en el negocio: el núcleo a **retener**.
- **Valor medio (27.9 %):** compradores regulares (≈11 compras), canasta amplia (~50
  categorías). Segmento con mayor **potencial de crecimiento** hacia el de alto valor.
- **Bajo valor / ocasionales (62.6 %):** la mayoría; pocas compras (≈4), canasta
  pequeña (≈4.5 categorías). Objetivo de campañas de **activación y aumento de frecuencia**.

La proyección PCA (pestaña *Segmentación*) muestra los tres grupos bien diferenciados;
el dashboard también presenta tamaños, la curva de silueta por K y la tabla de perfiles.
Las etiquetas se generan de forma *data-driven* (score de engagement + rasgo de
canasta), por lo que se adaptan a cualquier dataset.

**Artefactos:** `clustering_summary.json`, `cluster_profiles.csv`,
`cluster_scatter.csv` (muestreado a ≤5 000 puntos), `customer_clusters.parquet`.

### 4.2 Recomendador de productos (FP-Growth)

**Metodología.** Se arma una **canasta por transacción** (conjunto de categorías) y se
aplica **FP-Growth** (MLlib) para extraer itemsets frecuentes y reglas
`antecedente → consecuente` con **confianza** y **lift**. Parámetros: `minSupport =
0.05`, `minConfidence = 0.3` (ajustables en `src/config.py`; se eligió 0.05 porque
con datos densos —pocas categorías muy frecuentes— un soporte mayor evita explosión
combinatoria y mantiene reglas significativas).

**Resultados.** Sobre 1 108 987 canastas: **452 itemsets frecuentes** y **843 reglas
de asociación**. Las reglas de mayor lift revelan patrones de co-compra reales y
coherentes con el mercado colombiano:

| Si compra (antecedente) | También compra (consecuente) | Confianza | Lift |
|---|---|---|---|
| HUEVOS, AREPAS | CUIDADO DE PISOS | 0.49 | **4.08** |
| HUEVOS, VERDURAS DE FRUTOS | AROMATICAS CONDIMENTOS | 0.52 | 4.06 |
| CUIDADO DE PISOS, HUEVOS | AREPAS | **0.79** | 3.91 |
| AROMATICAS CONDIMENTOS | VERDURAS RAIZ/TUBÉRCULO (peso fijo) | 0.42 | 3.81 |

Se aprecia un **clúster de desayuno** (HUEVOS + AREPAS + AROMÁTICAS + VERDURAS) y
afinidad entre artículos de **aseo del hogar**. El sistema cubre los dos casos del
enunciado:

- **Dado un producto** (`product_recommendations.json`): p. ej. *ACEITE DE COCINA →
  CUIDADO DE LA ROPA (conf 0.67, lift 2.85)*, *CARNES PROCESADAS (lift 2.82)*,
  *LECHE LIQUIDA (lift 2.06)*.
- **Dado un cliente** (`customer_recommendations.json`): el modelo (`model.transform`)
  sugiere categorías a partir de la canasta histórica del cliente (se exportan los
  1 000 clientes más activos para el dashboard; el modelo generaliza a todos).

**Artefactos:** `recommender_summary.json`, `association_rules.csv` (843),
`frequent_itemsets.csv`, `product_recommendations.json`, `customer_recommendations.json`.

### 4.3 Generación de nuevos resultados (incorporación de nuevos datos)

El sistema cumple el requisito C: al incorporar una nueva fuente, **todos** los
resultados se regeneran sin tocar código:

```bash
# Dataset crudo tipo DataSet.zip:
python -m src.prepare_dataset data/raw/DataSet data/processed/transacciones_std.parquet
./run_pipeline.sh data/processed/transacciones_std.parquet
# o un CSV estándar directamente:
./run_pipeline.sh ruta/a/transacciones.csv
./run_app.sh   # el dashboard refleja los nuevos resultados
```

Cada corrida se archiva en `output/runs/<timestamp>/` para trazabilidad.

---

## v. Conclusiones y posibles aplicaciones empresariales

### 5.1 Conclusiones técnicas

- Se construyó una **solución tecnológica integral y funcional**: ingesta de un
  dataset real multi-archivo (~10.6 M de registros), pipeline distribuido en PySpark
  y dashboard web de 4 pestañas, con procesamiento y visualización **desacoplados** y
  resultados **reproducibles**.
- El **análisis descriptivo** revela un supermercado de canasta básica con fuerte
  **estacionalidad de fin de semana** y una distribución de clientes muy sesgada.
- La **segmentación K-Means** (K=3, silueta 0.62) entrega tres grupos nítidos y
  accionables: un 9.5 % de *power buyers* que concentra el grueso del consumo, un 28 %
  de regulares con potencial de crecimiento y un 63 % de ocasionales.
- El **recomendador FP-Growth** produce **843 reglas** con lift hasta ~4, capturando
  co-compras reales (desayuno, aseo del hogar) y habilitando recomendaciones por
  producto y por cliente.

### 5.2 Aplicaciones empresariales

- **Retención y crecimiento por segmento:** fidelizar a los *power buyers* (9 %),
  diseñar incentivos de frecuencia para los regulares (27 %) y campañas de activación
  para los ocasionales (63 %).
- **Cross-selling y layout:** las reglas de asociación (p. ej. HUEVOS↔AREPAS↔AROMÁTICAS)
  guían ubicación de góndolas, *bundles* y recomendaciones "también compran".
- **Planeación operativa:** el pico de **fin de semana** orienta dotación de personal,
  reabastecimiento e inventario.
- **Marketing dirigido:** recomendaciones personalizadas por cliente a partir de su
  canasta histórica.
- **Escalabilidad:** al estar en Spark, el mismo pipeline procesa volúmenes mayores
  moviéndose a un clúster sin reescritura.

### 5.3 Trabajo futuro

- Complementar las reglas de asociación con **filtrado colaborativo (ALS)**.
- Incorporar variables temporales (estilo RFM) y por tienda a la segmentación.
- Orquestar la corrida automática del pipeline ante la llegada de nuevos archivos.

---

## Anexo — Cómo ejecutar

```bash
# 1) (solo dataset crudo tipo DataSet.zip) estandarizar a Parquet
python -m src.prepare_dataset data/raw/DataSet data/processed/transacciones_std.parquet

# 2) Pipeline (procesa los datos y genera output/latest/)
./run_pipeline.sh data/processed/transacciones_std.parquet   # dataset real
./run_pipeline.sh                                             # CSV de ejemplo

# 3) Dashboard (4 pestañas: Resumen · Visualizaciones · Segmentación · Recomendador)
./run_app.sh    # http://localhost:8501
```

> **Nota de recursos.** El dataset real (~10.6 M filas) requiere memoria de Spark; el
> pipeline usa `spark.driver.memory = 8 GB` por defecto (ajustable con la variable de
> entorno `SPARK_DRIVER_MEMORY`, p. ej. `SPARK_DRIVER_MEMORY=4g`).

**Artefactos en `output/latest/`:** `kpis.json`, `quality_report.json`,
`run_summary.json`, `top_products.csv`, `top_customers.csv`, `daily_sales.csv`,
`category_summary.csv`, `dow_activity.csv`, `clean_data.parquet`,
`customer_features.parquet`, `customer_clusters.parquet`, `cluster_profiles.csv`,
`cluster_scatter.csv`, `clustering_summary.json`, `association_rules.csv`,
`frequent_itemsets.csv`, `product_recommendations.json`,
`customer_recommendations.json`, `recommender_summary.json`.
