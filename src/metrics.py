import json
from pyspark.sql import DataFrame
from pyspark.sql import functions as F
from pathlib import Path


def compute_and_save(df: DataFrame, output_dir: Path) -> dict:
    output_dir.mkdir(parents=True, exist_ok=True)

    df = _add_time_cols(df)

    total_units = df.agg(F.sum("quantity")).collect()[0][0] or 0
    n_transactions = df.select("transaction_id").distinct().count()
    n_customers = df.select("customer_id").distinct().count()
    n_products = df.select("product_id").distinct().count()
    n_categories = df.select("category").distinct().count()

    kpis = {
        "total_units": float(total_units),
        "n_transactions": int(n_transactions),
        "n_customers": int(n_customers),
        "n_products": int(n_products),
        "n_categories": int(n_categories),
    }
    with open(output_dir / "kpis.json", "w") as f:
        json.dump(kpis, f, indent=2)

    top_products = (
        df.groupBy("product_id", "category")
        .agg(F.sum("quantity").alias("total_units"), F.countDistinct("transaction_id").alias("n_transactions"))
        .orderBy(F.desc("total_units"))
        .limit(10)
    )
    _to_csv(top_products, output_dir / "top_products.csv")

    top_customers = (
        df.groupBy("customer_id")
        .agg(
            F.countDistinct("transaction_id").alias("n_transactions"),
            F.sum("quantity").alias("total_units"),
            F.countDistinct("product_id").alias("distinct_products"),
        )
        .orderBy(F.desc("n_transactions"))
        .limit(10)
    )
    _to_csv(top_customers, output_dir / "top_customers.csv")

    daily_sales = (
        df.groupBy("date")
        .agg(
            F.sum("quantity").alias("total_units"),
            F.countDistinct("transaction_id").alias("n_transactions"),
        )
        .orderBy("date")
    )
    _to_csv(daily_sales, output_dir / "daily_sales.csv")

    category_summary = (
        df.groupBy("category")
        .agg(
            F.sum("quantity").alias("total_units"),
            F.countDistinct("transaction_id").alias("n_transactions"),
            F.countDistinct("customer_id").alias("n_customers"),
        )
        .orderBy(F.desc("total_units"))
    )
    _to_csv(category_summary, output_dir / "category_summary.csv")

    dow_activity = (
        df.groupBy("day_of_week")
        .agg(
            F.sum("quantity").alias("total_units"),
            F.countDistinct("transaction_id").alias("n_transactions"),
        )
        .orderBy("day_of_week")
    )
    _to_csv(dow_activity, output_dir / "dow_activity.csv")

    return kpis


def _add_time_cols(df: DataFrame) -> DataFrame:
    df = df.withColumn("parsed_dt", F.to_timestamp(F.col("datetime")))
    if df.filter(F.col("parsed_dt").isNull()).count() > df.count() * 0.5:
        df = df.withColumn("parsed_dt", F.to_timestamp(F.col("datetime"), "M/d/yyyy H:mm"))
    df = (
        df.withColumn("date", F.to_date(F.col("parsed_dt")))
          .withColumn("day_of_week", F.dayofweek(F.col("parsed_dt")))
          .withColumn("hour", F.hour(F.col("parsed_dt")))
          .withColumn("week", F.weekofyear(F.col("parsed_dt")))
    )
    return df


def _to_csv(df: DataFrame, path: Path):
    pdf = df.toPandas()
    pdf.to_csv(path, index=False)
