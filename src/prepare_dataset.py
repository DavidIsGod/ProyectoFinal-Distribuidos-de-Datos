"""Adaptador de ingesta para el dataset real de transacciones (DataSet.zip).

El dataset real viene en varios archivos, delimitados por '|' y sin encabezado:

  DataSet/Products/Categories.csv        -> codigo | nombre_categoria  (50 categorias)
  DataSet/Products/ProductCategory.csv   -> producto | categoria       (catalogo, no usado en transacciones)
  DataSet/Transactions/NNN_Tran.csv      -> fecha | tienda | cliente | <codigos de categoria separados por espacio>

Cada linea de un archivo *_Tran.csv es una CANASTA (un viaje de compra de un
cliente en una tienda y fecha), y el ultimo campo lista las CATEGORIAS compradas.
El dataset NO registra productos individuales en las transacciones, asi que la
unidad de "item" comprado es la categoria: por eso product_id = categoria.

Este modulo transforma esa estructura al esquema estandar que consume el pipeline
y lo guarda en Parquet:

  transaction_id | datetime | customer_id | product_id | category | quantity | store_id

Uso:
  python -m src.prepare_dataset <ruta_a_DataSet> [<parquet_salida>]
"""
import sys
from pathlib import Path

from pyspark.sql import SparkSession
from pyspark.sql import functions as F

from src.config import BASE_DIR, DATA_PROCESSED


def build(spark: SparkSession, dataset_dir: str, output_path: str) -> str:
    dataset_dir = Path(dataset_dir)
    cats_csv = str(dataset_dir / "Products" / "Categories.csv")
    trans_glob = str(dataset_dir / "Transactions" / "*_Tran.csv")

    # Catalogo de categorias: codigo -> nombre.
    categories = (
        spark.read.option("sep", "|").option("header", "false").csv(cats_csv)
        .select(
            F.trim(F.col("_c0")).alias("cat_code"),
            F.trim(F.col("_c1")).alias("category"),
        )
        .where(F.col("cat_code").rlike("^[0-9]+$"))
    )

    # Canastas: fecha | tienda | cliente | "cod cod cod ...".
    raw = (
        spark.read.option("sep", "|").option("header", "false").csv(trans_glob)
        .select(
            F.col("_c0").alias("datetime"),
            F.trim(F.col("_c1").cast("string")).alias("store_id"),
            F.trim(F.col("_c2").cast("string")).alias("customer_id"),
            F.col("_c3").alias("items_str"),
        )
        .where(F.col("items_str").isNotNull())
    )

    # Un transaction_id unico por canasta (antes de explotar las categorias).
    raw = raw.withColumn("transaction_id", F.concat(F.lit("T"), F.monotonically_increasing_id().cast("string")))

    # Explotar la lista de categorias: cada categoria de la canasta es una fila.
    exploded = (
        raw.withColumn("cat_code", F.explode(F.split(F.trim(F.col("items_str")), "\\s+")))
        .where(F.col("cat_code").rlike("^[0-9]+$"))
        .join(F.broadcast(categories), "cat_code", "left")
    )

    standardized = exploded.select(
        "transaction_id",
        "datetime",
        "customer_id",
        # product_id = categoria (la transaccion solo registra categorias).
        F.coalesce(F.col("category"), F.concat(F.lit("CATEGORIA "), F.col("cat_code"))).alias("product_id"),
        F.coalesce(F.col("category"), F.concat(F.lit("CATEGORIA "), F.col("cat_code"))).alias("category"),
        F.lit(1.0).alias("quantity"),
        "store_id",
    )

    standardized.write.mode("overwrite").parquet(output_path)
    return output_path


def main():
    dataset_dir = sys.argv[1] if len(sys.argv) > 1 else str(BASE_DIR / "data" / "raw" / "DataSet")
    output_path = sys.argv[2] if len(sys.argv) > 2 else str(DATA_PROCESSED / "transacciones_std.parquet")
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)

    spark = (
        SparkSession.builder.appName("PrepareDataset").master("local[*]")
        .config("spark.sql.shuffle.partitions", "16")
        .getOrCreate()
    )
    spark.sparkContext.setLogLevel("ERROR")
    print(f"[prepare] Leyendo dataset crudo de {dataset_dir}")
    out = build(spark, dataset_dir, output_path)
    df = spark.read.parquet(out)
    print(f"[prepare] Filas estandarizadas: {df.count():,}")
    print(f"[prepare] Transacciones: {df.select('transaction_id').distinct().count():,}")
    print(f"[prepare] Clientes: {df.select('customer_id').distinct().count():,}")
    print(f"[prepare] Categorias: {df.select('category').distinct().count():,}")
    print(f"[prepare] Tiendas: {[r['store_id'] for r in df.select('store_id').distinct().collect()]}")
    print(f"[prepare] Guardado en {out}")
    spark.stop()


if __name__ == "__main__":
    main()
