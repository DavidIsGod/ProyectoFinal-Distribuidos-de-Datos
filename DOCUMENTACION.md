# Documentacion Tecnica — Proyecto Final Datos Distribuidos
## Analisis y Modelado Analitico de Transacciones de Supermercado

**Version:** 2.0  
**Fecha:** Junio 2026  
**Entregas cubiertas:** Resumen Ejecutivo + Visualizaciones Analiticas + Analisis
Avanzado (Segmentacion K-Means, Recomendador FP-Growth e incorporacion de nuevos
datos). El informe tecnico esta en `INFORME.md`.

> **Actualizacion v2.0.** Se agregaron los modulos `src/clustering.py` (K-Means),
> `src/recommender.py` (FP-Growth) y `src/prepare_dataset.py` (adaptador de ingesta
> del dataset real multi-archivo), las pestañas 3 (Segmentacion) y 4 (Recomendador)
> del dashboard, y soporte para leer Parquet estandarizado. El pipeline ahora corre
> sobre el dataset real (~10.6 M de registros, nivel categoria); ver `INFORME.md`.

---

## 1. Que es este proyecto

Este proyecto construye una solucion tecnologica completa para analizar transacciones de un supermercado. El dataset contiene registros de compras: que cliente compro, que producto, en que categoria, cuanta cantidad, en que tienda y en que fecha.

**La condicion mas importante del enunciado:** el dataset no tiene precios ni montos de pago. Por eso todo el analisis se basa en metricas de comportamiento: volumen de unidades, frecuencia de compra, diversidad de productos, dias de actividad, etc. Nunca se habla de rentabilidad ni ingresos monetarios.

**Lo que el sistema entrega:**
- Un pipeline de procesamiento en PySpark que limpia los datos y calcula metricas
- Un dashboard web interactivo en Streamlit donde el usuario puede explorar los resultados
- Archivos de salida persistidos en CSV, JSON y Parquet que separan el procesamiento de la visualizacion

---

## 2. Arquitectura general

La arquitectura sigue un patron batch analitico con cuatro capas:

```
CSV de transacciones
        |
        v
Pipeline PySpark  (src/)
  - data_loader.py   → carga y normaliza columnas
  - quality.py       → limpieza y validacion
  - metrics.py       → KPIs y datasets para graficas
  - features.py      → perfil numerico por cliente
  - pipeline.py      → orquestador principal
        |
        v
Resultados persistidos  (output/latest/)
  - kpis.json
  - top_products.csv
  - top_customers.csv
  - daily_sales.csv
  - category_summary.csv
  - dow_activity.csv
  - clean_data.parquet
  - customer_features.parquet
  - quality_report.json
  - run_summary.json
        |
        v
Dashboard Streamlit  (app.py)
  - Tab 1: Resumen Ejecutivo
  - Tab 2: Visualizaciones Analiticas
```

**Principio de diseno central:** el pipeline y el dashboard son completamente independientes. El pipeline corre primero, genera archivos, y el dashboard simplemente los lee. Esto permite:
- Depurar el pipeline sin tocar la interfaz
- Refrescar el dashboard con nuevos resultados
- Guardar evidencia historica de cada corrida
- Reproducir cualquier resultado anterior

---

## 3. Estructura de carpetas

```
proyectoFinal/
|-- app.py                        # Dashboard Streamlit (interfaz web)
|-- run_pipeline.sh               # Script para ejecutar el pipeline
|-- run_app.sh                    # Script para levantar el dashboard
|-- requirements.txt              # Dependencias Python
|-- generate_sample_data.py       # Generador de dataset sintetico de prueba
|-- DOCUMENTACION.md              # Este archivo
|
|-- data/
|   |-- raw/
|   |   └── transacciones.csv     # CSV de entrada (real o generado)
|   └── processed/                # Reservado para datos procesados intermedios
|
|-- output/
|   |-- latest/                   # Resultados de la ultima corrida (los lee el dashboard)
|   |   |-- kpis.json
|   |   |-- top_products.csv
|   |   |-- top_customers.csv
|   |   |-- daily_sales.csv
|   |   |-- category_summary.csv
|   |   |-- dow_activity.csv
|   |   |-- clean_data.parquet
|   |   |-- customer_features.parquet
|   |   |-- quality_report.json
|   |   └── run_summary.json
|   └── runs/
|       └── 2026-05-28_185852/    # Copia historica de cada corrida (trazabilidad)
|
|-- src/
|   |-- __init__.py
|   |-- config.py                 # Rutas y parametros globales
|   |-- data_loader.py            # Carga y normalizacion del CSV
|   |-- quality.py                # Limpieza y validacion de datos
|   |-- metrics.py                # Calculo de KPIs y datasets de graficas
|   |-- features.py               # Features por cliente para clustering
|   └── pipeline.py               # Orquestador principal
|
└── tests/
    └── test_quality.py           # (Reservado para Entrega 3)
```

---

## 4. Tecnologias usadas y por que

### 4.1 PySpark

PySpark es la API de Python para Apache Spark, el motor de procesamiento distribuido. Se eligio porque:

- Esta alineado con el curso de Datos Distribuidos y los talleres previos (semanas 7 y 9)
- Soporta DataFrames distribuidos, lo que significa que el mismo pipeline puede moverse a un cluster de Spark o a Google Dataproc con cambios minimos
- Incluye MLlib para K-Means y FP-Growth (necesarios en entregas posteriores)
- Permite escribir transformaciones declarativas (filter, groupBy, agg) que Spark optimiza internamente

En este proyecto Spark corre en modo `local[*]`, lo que significa que usa todos los nucleos de la maquina local sin necesidad de un cluster. Spark se instala junto con Java (OpenJDK 21).

### 4.2 Streamlit

Streamlit es una libreria de Python open-source que convierte scripts Python en aplicaciones web interactivas sin necesidad de escribir HTML, CSS ni JavaScript. Se eligio porque:

- Permite construir dashboards analiticos con pocas lineas de Python
- Soporta subida de archivos, selectores, botones, tablas y graficas
- Elimina la necesidad de construir un frontend separado
- Es suficiente para una demostracion funcional academica

El codigo del dashboard (`app.py`) es completamente original, escrito usando la API de Streamlit.

### 4.3 Plotly

Plotly es una libreria de graficas interactivas para Python. Streamlit la integra directamente. Se uso para:

- Graficas de barras horizontales (top productos, top clientes, categorias)
- Serie de tiempo (linea diaria)
- Pie chart de distribucion de categorias
- Boxplot de unidades por categoria
- Heatmap de correlacion entre features de cliente

Todas las graficas son interactivas: el usuario puede hacer zoom, pasar el cursor para ver valores exactos, y activar/desactivar series.

### 4.4 Formatos de salida

| Formato | Uso | Por que |
|---|---|---|
| CSV | Tablas pequenas para dashboard y revision manual | Legible sin herramientas especiales |
| JSON | KPIs, resumen de corrida, reporte de calidad | Facil de leer por clave en Python |
| Parquet | Datos procesados y features con esquema preservado | Formato columnar nativo de Spark, eficiente para lecturas posteriores |

---

## 5. Modulos del pipeline

### 5.1 `src/config.py` — Configuracion global

Define todas las rutas del proyecto como objetos `Path` de Python y los parametros del pipeline:

```python
BASE_DIR = Path(__file__).resolve().parent.parent
DATA_RAW = BASE_DIR / "data" / "raw"
OUTPUT_LATEST = BASE_DIR / "output" / "latest"
OUTPUT_RUNS = BASE_DIR / "output" / "runs"

SPARK_APP_NAME = "SupermercadoAnalytics"
SPARK_MASTER = "local[*]"
K_VALUES = [3, 5, 8]
FP_MIN_SUPPORT = 0.02
FP_MIN_CONFIDENCE = 0.3
TOP_N = 10
```

Centralizar rutas y parametros aqui evita hardcodear strings en cada modulo.

---

### 5.2 `src/data_loader.py` — Carga y normalizacion

**Problema que resuelve:** el dataset real puede venir con nombres de columnas diferentes segun su origen. Por ejemplo: `InvoiceNo`, `transaction`, `transactionId` son todas la misma columna.

**Como funciona:**

1. Spark lee el CSV con `spark.read.csv(path, header=True, inferSchema=True)`
2. El modulo tiene un diccionario que mapea todas las variantes posibles al nombre estandar:

```python
COLUMN_MAP = {
    "invoiceno": "transaction_id",
    "transaction": "transaction_id",
    "customerid": "customer_id",
    "stockcode": "product_id",
    "quantity": "quantity",
    "cantidad": "quantity",
    "qty": "quantity",
    # ... etc
}
```

3. Recorre las columnas del CSV, convierte el nombre a minusculas, busca en el mapa, y renombra si hay coincidencia
4. Verifica que las columnas obligatorias existan: `transaction_id`, `datetime`, `customer_id`, `product_id`, `category`, `quantity`
5. Si no existe `store_id`, la crea con valor `"unknown"`
6. Convierte `quantity` a tipo `Double` para garantizar aritmetica correcta

**Salida:** un Spark DataFrame con columnas estandarizadas.

---

### 5.3 `src/quality.py` — Limpieza y validacion

**Principio:** la limpieza es conservadora. No se inventan valores, no se imputan promedios. Los registros invalidos se reportan y se excluyen del analisis.

**Que valida y en que orden:**

1. **Duplicados exactos** — `df.dropDuplicates()`: elimina filas identicas en todas las columnas
2. **Cantidad invalida** — `quantity IS NOT NULL AND quantity > 0`: elimina filas con cantidad nula, cero o negativa (no tiene sentido una compra de 0 unidades)
3. **Fecha nula** — `datetime IS NOT NULL`: elimina filas sin fecha
4. **Campos obligatorios nulos** — `transaction_id`, `customer_id`, `product_id`, `category` no pueden ser nulos
5. **Estandarizacion de strings** — aplica `trim()` a todos los campos de texto para eliminar espacios en blanco accidentales
6. **store_id faltante** — si es nulo, lo reemplaza con `"unknown"` via `coalesce()`

**Salida:**
- DataFrame limpio
- Archivo `quality_report.json` con este esquema:

```json
{
  "input_rows": 28049,
  "valid_rows": 28049,
  "discarded_rows": 0,
  "discarded_pct": 0.0,
  "duplicates_removed": 0,
  "invalid_quantity_rows": 0,
  "invalid_datetime_rows": 0,
  "missing_field_rows": 0
}
```

Este reporte aparece en el dashboard en un expander dentro de la pestana Resumen Ejecutivo.

---

### 5.4 `src/metrics.py` — KPIs y datasets de graficas

Este modulo es el corazon del Resumen Ejecutivo. Usa agregaciones de Spark para calcular todos los indicadores.

**Primero agrega columnas de tiempo:**

```python
df = df.withColumn("parsed_dt", F.to_timestamp(F.col("datetime")))
df = df.withColumn("date", F.to_date(F.col("parsed_dt")))
df = df.withColumn("day_of_week", F.dayofweek(F.col("parsed_dt")))
df = df.withColumn("hour", F.hour(F.col("parsed_dt")))
df = df.withColumn("week", F.weekofyear(F.col("parsed_dt")))
```

**KPIs globales (guardados en `kpis.json`):**

| KPI | Calculo Spark |
|---|---|
| Total unidades | `df.agg(F.sum("quantity"))` |
| Numero de transacciones | `df.select("transaction_id").distinct().count()` |
| Numero de clientes | `df.select("customer_id").distinct().count()` |
| Numero de productos | `df.select("product_id").distinct().count()` |
| Numero de categorias | `df.select("category").distinct().count()` |

**Datasets para graficas:**

- `top_products.csv` — `GROUP BY product_id, category` → `SUM(quantity)`, `COUNT DISTINCT(transaction_id)` → `ORDER BY total_units DESC LIMIT 10`
- `top_customers.csv` — `GROUP BY customer_id` → transacciones, unidades, productos distintos → `ORDER BY n_transactions DESC LIMIT 10`
- `daily_sales.csv` — `GROUP BY date` → unidades y transacciones por dia → `ORDER BY date`
- `category_summary.csv` — `GROUP BY category` → unidades, transacciones, clientes → `ORDER BY total_units DESC`
- `dow_activity.csv` — `GROUP BY day_of_week` → unidades y transacciones por dia de la semana

Todos se convierten a Pandas con `df.toPandas()` y se guardan como CSV para que Streamlit los lea directamente sin necesitar Spark activo.

---

### 5.5 `src/features.py` — Features por cliente

Este modulo construye una tabla donde cada fila es un cliente y cada columna es una caracteristica numerica de su comportamiento de compra. Es la base para el clustering K-Means de Entrega 4.

**Features calculadas con Spark:**

| Feature | Descripcion | Calculo |
|---|---|---|
| `purchase_frequency` | Numero de transacciones del cliente | `COUNT DISTINCT(transaction_id)` |
| `total_units` | Suma total de unidades compradas | `SUM(quantity)` |
| `avg_units_per_transaction` | Promedio de unidades por transaccion | `SUM / COUNT DISTINCT` |
| `distinct_products` | Productos distintos comprados | `COUNT DISTINCT(product_id)` |
| `distinct_categories` | Categorias distintas compradas | `COUNT DISTINCT(category)` |
| `distinct_stores` | Tiendas visitadas | `COUNT DISTINCT(store_id)` |
| `active_days` | Dias distintos con al menos una compra | `COUNT DISTINCT(date)` |
| `days_since_first_purchase` | Antiguedad relativa dentro del dataset | `datediff(max_date, first_date)` |
| `units_per_active_day` | Intensidad de compra en dias activos | `total_units / active_days` |

Si el numero de categorias es 15 o menos, tambien calcula la proporcion de unidades por categoria por cliente (por ejemplo `cat_lacteos_share = 0.23` significa que el 23% de lo que compra ese cliente es lacteos).

**Salida:** `customer_features.parquet` — formato columnar con esquema preservado, listo para ser leido por el modulo de clustering.

---

### 5.6 `src/pipeline.py` — Orquestador principal

Controla la ejecucion completa en orden:

```
1. Crear SparkSession (local[*], log level ERROR)
2. Cargar CSV → data_loader.load()
3. Validar y limpiar → quality.validate_and_clean()
4. Guardar clean_data.parquet
5. Calcular metricas ejecutivas → metrics.compute_and_save()
6. Construir features por cliente → features.build_customer_features()
7. Guardar run_summary.json
8. Copiar output/latest/ a output/runs/<timestamp>/
9. Detener SparkSession
```

El `run_summary.json` contiene:

```json
{
  "run_timestamp": "2026-05-28_185852",
  "input_csv": "data/raw/transacciones.csv",
  "quality": { ... },
  "kpis": { ... },
  "stage": "entrega2"
}
```

Este archivo lo muestra el dashboard como encabezado para indicar cuando fue la ultima corrida y con que datos.

---

## 6. Dashboard Streamlit (`app.py`)

### Como funciona Streamlit

Streamlit ejecuta el script `app.py` de arriba hacia abajo cada vez que el usuario interactua con algun elemento (un selector, un boton, etc.). El estado se maneja automaticamente. No hay endpoints ni rutas: todo es Python lineal.

El dashboard corre en `http://localhost:8501` y esta organizado en dos pestanas.

### Pestana 1 — Resumen Ejecutivo

**Que muestra:**

1. **Encabezado de corrida** — timestamp y CSV usado, leido de `run_summary.json`
2. **5 tarjetas de KPI** — `st.metric()` con total unidades, transacciones, clientes, productos, categorias. Datos de `kpis.json`
3. **Expander de calidad** — muestra filas entrada, filas validas y descartadas. Datos de `quality_report.json`
4. **Top 10 Productos** — grafica de barras horizontales (`plotly.express.bar` con `orientation="h"`), coloreada por categoria. Datos de `top_products.csv`
5. **Top 10 Clientes** — grafica de barras horizontales con intensidad de color segun unidades totales. Datos de `top_customers.csv`
6. **Distribucion por Categoria** — pie chart con agujero central (donut). Datos de `category_summary.csv`
7. **Dias Pico de Compra** — top 10 dias con mas transacciones, grafica de barras verticales. Datos de `daily_sales.csv`

### Pestana 2 — Visualizaciones Analiticas

**Que muestra:**

1. **Serie de tiempo diaria** — grafica de linea con todos los dias del dataset. El usuario puede elegir entre ver "Unidades" o "Transacciones" con un radio button. Datos de `daily_sales.csv`

2. **Actividad por Dia de Semana** — barras verticales del 1 (domingo) al 7 (sabado) mostrando cuantas unidades se vendieron cada dia de la semana. Los numeros se mapean a nombres (Lun, Mar, etc.). Datos de `dow_activity.csv`

3. **Volumen por Categoria** — barras horizontales con intensidad de color segun numero de transacciones. Permite ver que categoria vende mas en volumen vs. en frecuencia de compra. Datos de `category_summary.csv`

4. **Boxplot por Categoria** — muestra la distribucion de unidades por transaccion para cada categoria. Revela si hay outliers (compras muy grandes). Si hay mas de 20 categorias, aparece un multiselect para filtrar. Datos leidos directamente de `clean_data.parquet` con Pandas

5. **Heatmap de Correlacion** — matriz de correlacion entre todas las features numericas del cliente. Permite ver, por ejemplo, si los clientes que compran con mas frecuencia tambien tienen mayor diversidad de productos. Datos de `customer_features.parquet`

---

## 7. Datos de prueba

El archivo `generate_sample_data.py` genera un dataset sintetico cuando no hay un CSV real disponible. Genera:

- **500 clientes** unicos (C0001 a C0500)
- **8000 transacciones** con entre 1 y 6 items cada una (total ~28,000 filas)
- **8 categorias**: Lacteos, Granos, Bebidas, Carnes, Frutas, Verduras, Limpieza, Panaderia
- **32 productos** (4 por categoria)
- **4 tiendas**: S001, S002, S003, S004
- **Fechas**: todo el ano 2024 con distribucion uniforme
- **Cantidades**: entre 1 y 10 unidades por item

Los datos se guardan en `data/raw/transacciones.csv`.

---

## 8. Como ejecutar el proyecto

### Requisitos previos

- Python 3.10 o superior
- Java 11 o superior (necesario para Spark)
- El entorno virtual `.venv` ya esta creado en la carpeta del proyecto

### Instalar dependencias (primera vez)

```bash
cd proyectoFinal
# Con uv (recomendado, ya instalado):
uv pip install --python .venv/bin/python pyspark streamlit plotly pandas numpy pyarrow
```

### Ejecutar el pipeline

```bash
./run_pipeline.sh
# Si no hay CSV en data/raw/, genera uno automaticamente
# El script hace: PYTHONPATH=. .venv/bin/python -m src.pipeline data/raw/transacciones.csv
```

**Con un CSV propio:**

```bash
./run_pipeline.sh ruta/a/mi/archivo.csv
```

### Levantar el dashboard

```bash
./run_app.sh
# Abre http://localhost:8501 en el navegador
```

### Ver los resultados directamente

```bash
cat output/latest/kpis.json
cat output/latest/quality_report.json
ls output/runs/   # lista de corridas historicas
```

---

## 9. Como cumple la rubrica de Entrega 2

| Requisito | Estado | Implementacion |
|---|---|---|
| Carga y limpieza de datos | Completo | `data_loader.py` normaliza columnas, `quality.py` filtra invalidos y reporta descartados |
| KPIs principales | Completo | `metrics.py` calcula 5 KPIs globales, guardados en `kpis.json` y mostrados como tarjetas en el dashboard |
| Top 10 productos | Completo | `top_products.csv` + grafica de barras horizontales con color por categoria |
| Top 10 clientes | Completo | `top_customers.csv` + grafica de barras horizontales con intensidad por unidades |
| Categorias destacadas | Completo | `category_summary.csv` + pie chart y barras en dos pestanas distintas |
| Serie de tiempo | Completo | `daily_sales.csv` + grafica de linea con selector de metrica |
| Boxplot | Completo | Generado desde `clean_data.parquet`, con multiselect si hay muchas categorias |
| Heatmap | Completo | Correlacion entre features de cliente desde `customer_features.parquet` |
| Dashboard Streamlit funcional | Completo | `app.py` con dos pestanas, corriendo en `http://localhost:8501` |
| Solucion no queda en consola/notebook | Completo | Todo el resultado es una aplicacion web interactiva |
| Sin metricas monetarias | Completo | Solo unidades, frecuencia y diversidad, nunca precios ni ingresos |
| Persistencia de resultados | Completo | CSV, JSON y Parquet en `output/latest/`, con copia historica en `output/runs/` |

---

## 10. Estado de las entregas

### Entrega 3 — Codigo Fuente e Informe (5 de junio) — COMPLETO
- Pipeline completo (`src/pipeline.py`) con todas las etapas, incluido el analisis avanzado
- Scripts de ejecucion reproducibles (`run_pipeline.sh` detecta dataset crudo y lo estandariza)
- Informe tecnico en `INFORME.md` (descripcion de datos, metodologia, hallazgos, resultados de modelos, conclusiones)
- Adaptador de ingesta `src/prepare_dataset.py` para el dataset real

### Entrega 4 — Analisis Avanzado (9 y 10 de junio) — IMPLEMENTADO
- `src/clustering.py` — K-Means con VectorAssembler, StandardScaler, seleccion por silhouette y PCA 2D
- `src/recommender.py` — FP-Growth: reglas de asociacion + recomendaciones por producto y por cliente
- Pestana 3 del dashboard: Segmentacion de Clientes (scatter PCA, tamaños, silueta por K, perfiles)
- Pestana 4 del dashboard: Recomendador (por producto o por cliente + tabla de reglas)
- Pestana 5 del dashboard: Nuevos Datos (subir CSV, ejecutar pipeline y refrescar resultados)
- Incorporacion de nuevos datos: tambien por terminal con `run_pipeline.sh <ruta>`

### Posibles mejoras futuras
- Filtrado colaborativo (ALS) como complemento del recomendador
- Pestana de carga interactiva de CSV desde el propio dashboard
- Orquestacion automatica ante llegada de nuevos archivos
