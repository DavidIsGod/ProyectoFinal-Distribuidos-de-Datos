from pyspark.sql import SparkSession, DataFrame
from pyspark.sql import functions as F
from pyspark.sql.types import DoubleType
from pathlib import Path

COLUMN_MAP = {
    "invoiceno": "transaction_id", "transaction": "transaction_id", "transactionid": "transaction_id",
    "date": "datetime", "fecha": "datetime", "timestamp": "datetime",
    "customerid": "customer_id", "cliente": "customer_id", "customer": "customer_id",
    "stockcode": "product_id", "producto": "product_id", "product": "product_id",
    "category": "category", "categoria": "category",
    "quantity": "quantity", "cantidad": "quantity", "qty": "quantity",
    "store": "store_id", "tienda": "store_id", "point_of_sale": "store_id", "storeid": "store_id",
}

REQUIRED = {"transaction_id", "datetime", "customer_id", "product_id", "category", "quantity"}


def load(spark: SparkSession, path: str) -> DataFrame:
    if _is_parquet(path):
        # Dataset ya estandarizado (p. ej. salida de src.prepare_dataset).
        df = spark.read.parquet(path)
    else:
        df = spark.read.option("header", "true").option("inferSchema", "true").csv(path)
    df = _normalize_columns(df)
    _check_required(df)
    if "store_id" not in df.columns:
        df = df.withColumn("store_id", F.lit("unknown"))
    df = df.withColumn("quantity", F.col("quantity").cast(DoubleType()))
    return df


def _is_parquet(path: str) -> bool:
    p = Path(path)
    if path.endswith(".parquet"):
        return True
    # Directorio de salida Spark (contiene _SUCCESS / part-*.parquet).
    return p.is_dir() and (
        (p / "_SUCCESS").exists() or any(p.glob("*.parquet"))
    )


def _normalize_columns(df: DataFrame) -> DataFrame:
    renamed = {}
    for col in df.columns:
        key = col.lower().strip().replace(" ", "_")
        if key in COLUMN_MAP:
            renamed[col] = COLUMN_MAP[key]
    for old, new in renamed.items():
        df = df.withColumnRenamed(old, new)
    return df


def _check_required(df: DataFrame):
    missing = REQUIRED - set(df.columns)
    if missing:
        raise ValueError(f"Columnas requeridas faltantes: {missing}")
