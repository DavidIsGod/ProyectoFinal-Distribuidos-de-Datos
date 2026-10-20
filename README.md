# Análisis y Modelado Analítico de Transacciones de Supermercado

Proyecto Final — **Procesamiento Distribuido de Datos**.

Solución analítica **batch** sobre transacciones de supermercado (sin precios): un
pipeline distribuido en **PySpark** calcula KPIs, segmenta clientes (K-Means) y
genera recomendaciones (FP-Growth); un dashboard **Streamlit + Plotly** explora los
resultados. Procesamiento y visualización están desacoplados mediante archivos
persistidos (CSV / JSON / Parquet).

## Documentos

- **`PROPUESTA_ARQUITECTURA.pdf`** — propuesta de arquitectura (Entrega 1).
- **`INFORME.md`** — informe técnico (descripción de datos, metodología, hallazgos,
  resultados de los modelos y conclusiones).
- **`DOCUMENTACION.md`** — documentación técnica detallada de cada módulo.

## Requisitos

- Python 3.10+ y Java 11+ (Spark). Dependencias en `requirements.txt`.

```bash
python -m venv .venv
.venv/bin/pip install -r requirements.txt
```

## Ejecución

```bash
# 1) Pipeline — genera output/latest/
./run_pipeline.sh                         # dataset de ejemplo (se genera si falta)
./run_pipeline.sh ruta/a/transacciones.csv   # un CSV estándar
./run_pipeline.sh data/raw/DataSet           # dataset crudo multi-archivo (se estandariza solo)

# 2) Dashboard — http://localhost:8501
./run_app.sh
```

> El dataset real (~10.6 M filas) requiere memoria de Spark: el pipeline usa
> `spark.driver.memory=8g` por defecto (ajustable con `SPARK_DRIVER_MEMORY=4g`).

## Dashboard (5 pestañas)

1. **Resumen Ejecutivo** — KPIs, top productos/clientes, categorías, días pico.
2. **Visualizaciones Analíticas** — serie de tiempo, actividad por día, boxplot, heatmap.
3. **Segmentación de Clientes** — K-Means: scatter PCA, tamaños, silueta por K, perfiles.
4. **Recomendador** — FP-Growth: recomendaciones por producto o por cliente + reglas.
5. **Nuevos Datos** — sube un CSV, ejecuta el pipeline y refresca todos los resultados.

## Demo web (`web/`)

Frontend estático en **React + Vite + Tailwind + Motion + Recharts** que presenta los resultados reales del pipeline: KPIs, tendencias diarias y semanales, segmentos K-Means sobre PCA, recomendador por producto y por cliente, y explorador de las 843 reglas.

```bash
python3 web/scripts/build_data.py   # compacta output/latest/ en web/public/data/
cd web && npm install && npm run dev
```

Al volver a correr el pipeline basta con repetir `build_data.py` para refrescar la demo.

## Estructura

```
app.py                  Dashboard Streamlit (5 pestañas)
run_pipeline.sh         Ejecuta el pipeline (estandariza dataset crudo si aplica)
run_app.sh              Levanta el dashboard
src/
  config.py             Rutas y parámetros (K, soporte FP-Growth, memoria Spark)
  prepare_dataset.py    Adaptador de ingesta del dataset crudo multi-archivo
  data_loader.py        Carga y normalización de columnas (CSV o Parquet)
  quality.py            Limpieza, validación y reporte de calidad
  metrics.py            KPIs y datasets para gráficas
  features.py           Features de comportamiento por cliente
  clustering.py         Segmentación K-Means (StandardScaler + silueta + PCA)
  recommender.py        Recomendador FP-Growth (reglas, por producto y por cliente)
  pipeline.py           Orquestador del pipeline completo
data/      raw/ (entrada) · processed/ (Parquet estandarizado)
output/    latest/ (última corrida, la lee el dashboard) · runs/<timestamp>/ (histórico)
```
