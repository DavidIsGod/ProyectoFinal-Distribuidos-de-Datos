import json
import os
import shutil
from datetime import datetime
from pathlib import Path

from pyspark.sql import SparkSession

from src.config import (
    SPARK_APP_NAME, SPARK_MASTER, OUTPUT_LATEST, OUTPUT_RUNS,
    SPARK_DRIVER_MEMORY, SPARK_SHUFFLE_PARTITIONS,
)
import src.data_loader as data_loader
import src.quality as quality
import src.metrics as metrics
import src.features as features
import src.clustering as clustering
import src.recommender as recommender


def create_spark() -> SparkSession:
    # spark.driver.memory debe estar disponible antes de lanzar la JVM; en modo
    # local el driver es tambien el executor, por eso se fija via env var.
    os.environ.setdefault("SPARK_DRIVER_MEMORY", SPARK_DRIVER_MEMORY)
    return (
        SparkSession.builder
        .appName(SPARK_APP_NAME)
        .master(SPARK_MASTER)
        .config("spark.ui.showConsoleProgress", "false")
        .config("spark.driver.memory", SPARK_DRIVER_MEMORY)
        .config("spark.driver.maxResultSize", "2g")
        .config("spark.sql.shuffle.partitions", str(SPARK_SHUFFLE_PARTITIONS))
        .getOrCreate()
    )


def run(input_csv: str, output_dir: Path = OUTPUT_LATEST) -> dict:
    output_dir.mkdir(parents=True, exist_ok=True)
    run_ts = datetime.now().strftime("%Y-%m-%d_%H%M%S")

    spark = create_spark()
    spark.sparkContext.setLogLevel("ERROR")

    print(f"[pipeline] Cargando {input_csv}")
    df_raw = data_loader.load(spark, input_csv)

    print("[pipeline] Validando calidad")
    df_clean, quality_report = quality.validate_and_clean(df_raw, output_dir)

    print(f"[pipeline] Filas validas: {quality_report['valid_rows']} / {quality_report['input_rows']}")

    df_clean.write.mode("overwrite").parquet(str(output_dir / "clean_data.parquet"))

    print("[pipeline] Calculando metricas ejecutivas")
    kpis = metrics.compute_and_save(df_clean, output_dir)

    print("[pipeline] Construyendo features por cliente")
    customer_features = features.build_customer_features(df_clean, output_dir)

    print("[pipeline] Segmentando clientes (K-Means)")
    clustering_summary = clustering.run(customer_features, output_dir)

    print("[pipeline] Generando recomendaciones (FP-Growth)")
    recommender_summary = recommender.run(df_clean, output_dir)

    run_summary = {
        "run_timestamp": run_ts,
        "input_csv": str(input_csv),
        "quality": quality_report,
        "kpis": kpis,
        "clustering": clustering_summary,
        "recommender": recommender_summary,
        "stage": "entrega4",
    }
    with open(output_dir / "run_summary.json", "w") as f:
        json.dump(run_summary, f, indent=2)

    run_archive = OUTPUT_RUNS / run_ts
    shutil.copytree(output_dir, run_archive, dirs_exist_ok=True)
    print(f"[pipeline] Resultados guardados en {output_dir}")
    print(f"[pipeline] Evidencia historica en {run_archive}")

    spark.stop()
    return run_summary


if __name__ == "__main__":
    import sys
    csv_path = sys.argv[1] if len(sys.argv) > 1 else str(Path(__file__).parent.parent / "data" / "raw" / "transacciones.csv")
    run(csv_path)
