import json
from pyspark.sql import DataFrame
from pyspark.sql import functions as F
from pathlib import Path


def validate_and_clean(df: DataFrame, output_dir: Path) -> tuple[DataFrame, dict]:
    input_rows = df.count()

    df = df.dropDuplicates()
    after_dedup = df.count()
    duplicates_removed = input_rows - after_dedup

    df = df.filter(F.col("quantity").isNotNull() & (F.col("quantity") > 0))
    after_qty = df.count()
    invalid_qty = after_dedup - after_qty

    df = df.filter(F.col("datetime").isNotNull())
    after_dt = df.count()
    invalid_dt = after_qty - after_dt

    df = df.filter(
        F.col("transaction_id").isNotNull() &
        F.col("customer_id").isNotNull() &
        F.col("product_id").isNotNull() &
        F.col("category").isNotNull()
    )
    valid_rows = df.count()
    missing_fields = after_dt - valid_rows

    df = df.withColumn("transaction_id", F.trim(F.col("transaction_id").cast("string")))
    df = df.withColumn("customer_id", F.trim(F.col("customer_id").cast("string")))
    df = df.withColumn("product_id", F.trim(F.col("product_id").cast("string")))
    df = df.withColumn("category", F.trim(F.col("category").cast("string")))
    df = df.withColumn("store_id", F.coalesce(F.trim(F.col("store_id").cast("string")), F.lit("unknown")))

    discarded = input_rows - valid_rows
    report = {
        "input_rows": input_rows,
        "valid_rows": valid_rows,
        "discarded_rows": discarded,
        "discarded_pct": round(discarded / input_rows * 100, 2) if input_rows > 0 else 0,
        "duplicates_removed": duplicates_removed,
        "invalid_quantity_rows": invalid_qty,
        "invalid_datetime_rows": invalid_dt,
        "missing_field_rows": missing_fields,
    }

    output_dir.mkdir(parents=True, exist_ok=True)
    with open(output_dir / "quality_report.json", "w") as f:
        json.dump(report, f, indent=2)

    return df, report
