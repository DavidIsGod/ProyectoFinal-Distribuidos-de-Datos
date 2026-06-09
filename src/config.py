import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_RAW = BASE_DIR / "data" / "raw"
DATA_PROCESSED = BASE_DIR / "data" / "processed"
OUTPUT_LATEST = BASE_DIR / "output" / "latest"
OUTPUT_RUNS = BASE_DIR / "output" / "runs"

DEFAULT_CSV = DATA_RAW / "transacciones.csv"

SPARK_APP_NAME = "SupermercadoAnalytics"
SPARK_MASTER = "local[*]"
# Memoria del driver/executor (modo local). Ajustable con la env var
# SPARK_DRIVER_MEMORY. Datasets grandes (millones de filas) requieren mas heap.
SPARK_DRIVER_MEMORY = os.environ.get("SPARK_DRIVER_MEMORY", "8g")
SPARK_SHUFFLE_PARTITIONS = int(os.environ.get("SPARK_SHUFFLE_PARTITIONS", "48"))

K_VALUES = [3, 5, 8]
# Umbrales de FP-Growth. min_support relativo al numero de canastas; con datasets
# densos (pocas categorias muy frecuentes) conviene un soporte mas alto.
FP_MIN_SUPPORT = float(os.environ.get("FP_MIN_SUPPORT", "0.05"))
FP_MIN_CONFIDENCE = float(os.environ.get("FP_MIN_CONFIDENCE", "0.3"))
TOP_N = 10

# Maximo de puntos a exportar para el scatter del dashboard (muestreo si hay mas).
SCATTER_MAX_POINTS = int(os.environ.get("SCATTER_MAX_POINTS", "5000"))
# Maximo de clientes para los que se exportan recomendaciones (los mas activos),
# para mantener manejable el CSV y el selector del dashboard.
CUSTOMER_RECS_LIMIT = int(os.environ.get("CUSTOMER_RECS_LIMIT", "1000"))
