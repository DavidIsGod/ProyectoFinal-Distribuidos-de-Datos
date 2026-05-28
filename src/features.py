from pyspark.sql import DataFrame
from pyspark.sql import functions as F
from pathlib import Path


def build_customer_features(df: DataFrame, output_dir: Path) -> DataFrame:
    df = df.withColumn("parsed_dt", F.to_timestamp(F.col("datetime")))
    if df.filter(F.col("parsed_dt").isNull()).count() > df.count() * 0.5:
        df = df.withColumn("parsed_dt", F.to_timestamp(F.col("datetime"), "M/d/yyyy H:mm"))
    df = df.withColumn("date", F.to_date(F.col("parsed_dt")))

    max_date = df.agg(F.max("date")).collect()[0][0]

    features = (
        df.groupBy("customer_id")
        .agg(
            F.countDistinct("transaction_id").alias("purchase_frequency"),
            F.sum("quantity").alias("total_units"),
            (F.sum("quantity") / F.countDistinct("transaction_id")).alias("avg_units_per_transaction"),
            F.countDistinct("product_id").alias("distinct_products"),
            F.countDistinct("category").alias("distinct_categories"),
            F.countDistinct("store_id").alias("distinct_stores"),
            F.countDistinct("date").alias("active_days"),
        )
    )

    first_date = df.groupBy("customer_id").agg(F.min("date").alias("first_date"))
    features = features.join(first_date, "customer_id")
    features = features.withColumn(
        "days_since_first_purchase",
        F.datediff(F.lit(max_date), F.col("first_date"))
    ).drop("first_date")

    features = features.withColumn(
        "units_per_active_day",
        F.col("total_units") / F.col("active_days")
    )

    cat_shares = _category_shares(df)
    if cat_shares is not None:
        features = features.join(cat_shares, "customer_id", "left")

    output_dir.mkdir(parents=True, exist_ok=True)
    features.write.mode("overwrite").parquet(str(output_dir / "customer_features.parquet"))

    return features


def _category_shares(df: DataFrame):
    n_cats = df.select("category").distinct().count()
    if n_cats > 15:
        return None
    cat_pivot = (
        df.groupBy("customer_id", "category")
        .agg(F.sum("quantity").alias("cat_units"))
    )
    total_per_customer = df.groupBy("customer_id").agg(F.sum("quantity").alias("total_units"))
    cat_pivot = cat_pivot.join(total_per_customer, "customer_id")
    cat_pivot = cat_pivot.withColumn("share", F.col("cat_units") / F.col("total_units"))
    categories = [r["category"] for r in df.select("category").distinct().collect()]
    result = cat_pivot.groupBy("customer_id").pivot("category", categories).agg(F.first("share")).fillna(0)
    safe_cols = [F.col(f"`{c}`").alias(f"cat_{c.lower().replace(' ', '_')}_share") for c in categories]
    result = result.select(["customer_id"] + safe_cols)
    return result
