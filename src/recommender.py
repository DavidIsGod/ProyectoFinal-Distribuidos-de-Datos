"""Recomendador de productos con FP-Growth (PySpark MLlib).

Construye una canasta por transaccion (conjunto de productos comprados juntos),
extrae itemsets frecuentes y reglas de asociacion, y produce dos tipos de
recomendacion exigidos en el enunciado:

  - Dado un PRODUCTO: otros productos que suelen comprarse junto a el.
  - Dado un CLIENTE: productos sugeridos a partir de lo que ya ha comprado.

Salidas:
  - frequent_itemsets.csv        : itemsets frecuentes y su soporte
  - association_rules.csv        : antecedente -> consecuente, confianza, lift
  - product_recommendations.csv  : producto -> productos recomendados (por lift)
  - customer_recommendations.csv : cliente -> productos recomendados
  - recommender_summary.json      : parametros y reglas principales
"""
import json
from pathlib import Path

from pyspark.sql import DataFrame
from pyspark.sql import functions as F
from pyspark.ml.fpm import FPGrowth

from src.config import FP_MIN_SUPPORT, FP_MIN_CONFIDENCE, TOP_N, CUSTOMER_RECS_LIMIT


def run(df_clean: DataFrame, output_dir: Path,
        min_support: float = FP_MIN_SUPPORT,
        min_confidence: float = FP_MIN_CONFIDENCE) -> dict:
    output_dir.mkdir(parents=True, exist_ok=True)

    # Canasta por transaccion: conjunto de productos distintos comprados juntos.
    baskets = (
        df_clean.groupBy("transaction_id")
        .agg(F.collect_set("product_id").alias("items"))
    )
    n_baskets = baskets.count()

    fp = FPGrowth(itemsCol="items", minSupport=min_support, minConfidence=min_confidence)
    model = fp.fit(baskets)

    # --- Itemsets frecuentes ---
    freq = (
        model.freqItemsets
        .withColumn("size", F.size("items"))
        .withColumn("support", F.round(F.col("freq") / F.lit(n_baskets), 4))
        .orderBy(F.desc("freq"))
    )
    freq_pdf = freq.withColumn("items", F.concat_ws(", ", "items")).limit(200).toPandas()
    freq_pdf.to_csv(output_dir / "frequent_itemsets.csv", index=False)

    # --- Reglas de asociacion ---
    rules = (
        model.associationRules
        .withColumn("confidence", F.round("confidence", 4))
        .withColumn("lift", F.round("lift", 4))
        .withColumn("support", F.round("support", 4) if "support" in model.associationRules.columns else F.lit(None))
        .orderBy(F.desc("lift"))
    )
    rules_pdf = (
        rules
        .withColumn("antecedent", F.concat_ws(", ", "antecedent"))
        .withColumn("consequent", F.concat_ws(", ", "consequent"))
        .toPandas()
    )
    rules_pdf.to_csv(output_dir / "association_rules.csv", index=False)
    n_rules = len(rules_pdf)

    # --- Dado un PRODUCTO: recomendaciones (reglas con antecedente unico) ---
    single = rules.filter(F.size("antecedent") == 1)
    prod_recs = (
        single
        .withColumn("product_id", F.col("antecedent")[0])
        .withColumn("recommended", F.explode("consequent"))
        .groupBy("product_id", "recommended")
        .agg(F.max("confidence").alias("confidence"), F.max("lift").alias("lift"))
        .orderBy("product_id", F.desc("lift"))
    )
    prod_recs.toPandas().to_json(
        output_dir / "product_recommendations.json", orient="records", force_ascii=False
    )

    # --- Dado un CLIENTE: el modelo predice productos sobre su canasta historica.
    # Se limita a los clientes mas activos (mayor diversidad de productos) para
    # que el CSV y el selector del dashboard sean manejables; el modelo igual
    # generaliza a cualquier cliente. ---
    customer_baskets = (
        df_clean.groupBy("customer_id")
        .agg(
            F.collect_set("product_id").alias("items"),
            F.countDistinct("transaction_id").alias("n_tx"),
        )
        .orderBy(F.desc("n_tx"))
        .limit(CUSTOMER_RECS_LIMIT)
    )
    cust_recs = (
        model.transform(customer_baskets)
        .select(
            "customer_id",
            F.concat_ws(", ", "items").alias("bought_products"),
            F.concat_ws(", ", F.slice("prediction", 1, TOP_N)).alias("recommended_products"),
            F.size("prediction").alias("n_recommended"),
            F.col("n_tx"),
        )
        .orderBy(F.desc("n_tx"))
    )
    cust_recs.toPandas().to_json(
        output_dir / "customer_recommendations.json", orient="records", force_ascii=False
    )

    top_rules = [
        {
            "antecedent": r["antecedent"], "consequent": r["consequent"],
            "confidence": float(r["confidence"]) if r["confidence"] is not None else None,
            "lift": float(r["lift"]) if r["lift"] is not None else None,
        }
        for _, r in rules_pdf.head(TOP_N).iterrows()
    ]
    summary = {
        "algorithm": "FP-Growth (reglas de asociacion sobre canastas de transaccion)",
        "min_support": min_support,
        "min_confidence": min_confidence,
        "n_baskets": int(n_baskets),
        "n_frequent_itemsets": int(model.freqItemsets.count()),
        "n_rules": int(n_rules),
        "top_rules_by_lift": top_rules,
    }
    with open(output_dir / "recommender_summary.json", "w") as f:
        json.dump(summary, f, indent=2, ensure_ascii=False)

    print(f"[recommender] canastas={n_baskets} itemsets={summary['n_frequent_itemsets']} reglas={n_rules}")
    return summary
