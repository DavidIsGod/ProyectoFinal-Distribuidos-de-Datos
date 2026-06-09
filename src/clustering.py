"""Segmentacion de clientes con K-Means (PySpark MLlib).

Lee la tabla de features por cliente, escala las variables, prueba varios
valores de K eligiendo el mejor por coeficiente de silueta, asigna cada cliente
a un cluster y genera una proyeccion 2D (PCA) para visualizar la segmentacion.

Salidas:
  - customer_clusters.parquet : cliente + features + cluster + coordenadas PCA
  - cluster_profiles.csv       : perfil promedio de cada cluster (sin escalar)
  - cluster_scatter.csv        : customer_id, cluster, label, pca_x, pca_y
  - clustering_summary.json     : K elegido, silueta por K, tamanos y etiquetas
"""
import json
from pathlib import Path

from pyspark.sql import DataFrame, SparkSession
from pyspark.sql import functions as F
from pyspark.ml.feature import VectorAssembler, StandardScaler, PCA
from pyspark.ml.clustering import KMeans
from pyspark.ml.evaluation import ClusteringEvaluator

from src.config import K_VALUES, SCATTER_MAX_POINTS

# Variables de comportamiento usadas para segmentar (sugeridas en el enunciado:
# frecuencia, productos distintos, volumen total, diversidad de categorias).
CLUSTER_FEATURES = [
    "purchase_frequency",
    "total_units",
    "avg_units_per_transaction",
    "distinct_products",
    "distinct_categories",
    "units_per_active_day",
]


def run(features_df: DataFrame, output_dir: Path, k_values=None) -> dict:
    k_values = k_values or K_VALUES
    output_dir.mkdir(parents=True, exist_ok=True)

    feature_cols = [c for c in CLUSTER_FEATURES if c in features_df.columns]
    df = features_df.na.fill(0, subset=feature_cols).cache()
    n_customers = df.count()

    # Ensamble de features -> escalado estandar (media 0, desviacion 1).
    assembler = VectorAssembler(inputCols=feature_cols, outputCol="features_raw")
    assembled = assembler.transform(df)
    scaler = StandardScaler(
        inputCol="features_raw", outputCol="features_scaled",
        withMean=True, withStd=True,
    )
    scaler_model = scaler.fit(assembled)
    scaled = scaler_model.transform(assembled).cache()

    # Seleccion de K por silueta (solo K validos: 2 <= k < n_customers).
    evaluator = ClusteringEvaluator(
        featuresCol="features_scaled", predictionCol="cluster", metricName="silhouette"
    )
    silhouette_by_k = {}
    best_k, best_score, best_model = None, -2.0, None
    for k in sorted(set(k_values)):
        if k < 2 or k >= n_customers:
            continue
        model = KMeans(featuresCol="features_scaled", predictionCol="cluster", k=k, seed=42).fit(scaled)
        score = evaluator.evaluate(model.transform(scaled))
        silhouette_by_k[str(k)] = round(float(score), 4)
        if score > best_score:
            best_k, best_score, best_model = k, score, model

    if best_model is None:  # dataset demasiado pequeno: un solo grupo
        best_k, best_score = 1, 0.0
        clustered = scaled.withColumn("cluster", F.lit(0))
    else:
        clustered = best_model.transform(scaled)

    # Proyeccion 2D para visualizar la separacion de los clusters.
    pca_model = PCA(k=2, inputCol="features_scaled", outputCol="pca").fit(clustered)
    clustered = pca_model.transform(clustered)
    clustered = (
        clustered
        .withColumn("pca_x", vector_element("pca", 0))
        .withColumn("pca_y", vector_element("pca", 1))
    )

    # Perfil promedio de cada cluster (en escala original, interpretable).
    profile = (
        clustered.groupBy("cluster")
        .agg(
            F.count(F.lit(1)).alias("n_customers"),
            *[F.round(F.avg(c), 2).alias(c) for c in feature_cols],
        )
        .orderBy("cluster")
    )
    profile_pdf = profile.toPandas()
    profile_pdf["pct_customers"] = (profile_pdf["n_customers"] / n_customers * 100).round(1)
    labels = _label_clusters(profile_pdf, feature_cols)
    profile_pdf["label"] = profile_pdf["cluster"].map(labels)
    profile_pdf.to_csv(output_dir / "cluster_profiles.csv", index=False)

    # Tabla para el scatter del dashboard (muestreo si hay demasiados clientes,
    # para que Plotly y el CSV se mantengan ligeros).
    scatter_df = clustered.select("customer_id", "cluster", "pca_x", "pca_y")
    if n_customers > SCATTER_MAX_POINTS:
        scatter_df = scatter_df.sample(False, SCATTER_MAX_POINTS / n_customers, seed=42)
    scatter = scatter_df.toPandas()
    scatter["label"] = scatter["cluster"].map(labels)
    scatter.to_csv(output_dir / "cluster_scatter.csv", index=False)

    # Persistencia completa (cliente + features + cluster + PCA).
    keep = ["customer_id"] + feature_cols + ["cluster", "pca_x", "pca_y"]
    clustered.select(keep).write.mode("overwrite").parquet(
        str(output_dir / "customer_clusters.parquet")
    )

    summary = {
        "algorithm": "KMeans (features escaladas con StandardScaler)",
        "features": feature_cols,
        "k_evaluated": sorted(silhouette_by_k.keys(), key=int),
        "silhouette_by_k": silhouette_by_k,
        "best_k": int(best_k),
        "best_silhouette": round(float(best_score), 4),
        "n_customers": int(n_customers),
        "cluster_sizes": {
            str(int(r.cluster)): int(r.n_customers) for r in profile_pdf.itertuples()
        },
        "cluster_labels": {str(k): v for k, v in labels.items()},
    }
    with open(output_dir / "clustering_summary.json", "w") as f:
        json.dump(summary, f, indent=2, ensure_ascii=False)

    print(f"[clustering] K elegido={best_k} silueta={best_score:.4f} clusters={summary['cluster_sizes']}")
    df.unpersist()
    scaled.unpersist()
    return summary


def vector_element(col, idx):
    """Extrae un componente de una columna de tipo Vector como Double."""
    from pyspark.sql.types import DoubleType

    @F.udf(DoubleType())
    def _get(v):
        return float(v[idx]) if v is not None else None

    return _get(F.col(col))


def _label_clusters(profile_pdf, feature_cols) -> dict:
    """Etiqueta cada cluster por su nivel de engagement (score compuesto sobre
    frecuencia, volumen y diversidad, z-normalizado) y un rasgo distintivo.

    El score ordena los clusters de mayor a menor valor; el rasgo distingue a
    los que tienen canasta inusualmente grande (volumen alto pero baja
    frecuencia) de los compradores habituales. Es data-driven, asi que se
    adapta a cualquier dataset real."""
    df = profile_pdf.copy()
    score_cols = [c for c in ("purchase_frequency", "total_units", "distinct_products")
                  if c in feature_cols]

    def _z(col):
        s = df[col]
        return (s - s.mean()) / s.std(ddof=0) if s.std(ddof=0) > 0 else s * 0.0

    df["_score"] = sum(_z(c) for c in score_cols) / len(score_cols)
    order = df.sort_values("_score", ascending=False).reset_index(drop=True)

    n = len(order)
    avg_basket = "avg_units_per_transaction"
    freq_col = "purchase_frequency"
    labels = {}
    for rank, r in order.iterrows():
        if rank == 0:
            tier = "alto valor"
        elif rank == n - 1:
            tier = "bajo valor (ocasionales)"
        elif rank < n / 2:
            tier = "valor medio-alto"
        else:
            tier = "valor medio-bajo"

        trait = ""
        if avg_basket in feature_cols and freq_col in feature_cols:
            big_basket = r[avg_basket] >= profile_pdf[avg_basket].quantile(0.66)
            low_freq = r[freq_col] <= profile_pdf[freq_col].quantile(0.5)
            if big_basket and low_freq:
                trait = " — canasta grande, baja frecuencia"
        labels[int(r["cluster"])] = f"Clientes de {tier}{trait}"
    return labels
