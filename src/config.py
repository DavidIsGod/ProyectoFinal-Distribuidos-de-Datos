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

K_VALUES = [3, 5, 8]
FP_MIN_SUPPORT = 0.02
FP_MIN_CONFIDENCE = 0.3
TOP_N = 10
