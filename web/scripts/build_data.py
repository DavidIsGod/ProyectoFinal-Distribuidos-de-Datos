"""Compacta output/latest/ en JSON livianos para el frontend web (web/public/data)."""
import csv
import json
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "output" / "latest"
OUT = ROOT / "web" / "public" / "data"
OUT.mkdir(parents=True, exist_ok=True)


def rows(name):
    with open(SRC / name, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def num(v):
    f = float(v)
    return int(f) if f.is_integer() else round(f, 4)


def dump(name, data):
    (OUT / name).write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")


clustering = json.loads((SRC / "clustering_summary.json").read_text())
recsum = json.loads((SRC / "recommender_summary.json").read_text())
run = json.loads((SRC / "run_summary.json").read_text())

dump("summary.json", {
    "kpis": json.loads((SRC / "kpis.json").read_text()),
    "quality": run["quality"],
    "run": run["run_timestamp"],
    "clustering": {k: clustering[k] for k in ("best_k", "best_silhouette", "silhouette_by_k", "cluster_sizes", "cluster_labels", "features")},
    "recommender": {k: recsum[k] for k in ("min_support", "min_confidence", "n_baskets", "n_frequent_itemsets", "n_rules")},
})

dump("daily.json", [{"d": r["date"], "u": num(r["total_units"]), "t": num(r["n_transactions"])} for r in rows("daily_sales.csv")])
dump("dow.json", [{"dow": int(r["day_of_week"]), "u": num(r["total_units"]), "t": num(r["n_transactions"])} for r in rows("dow_activity.csv")])
dump("categories.json", [
    {"c": r["category"], "u": num(r["total_units"]), "t": num(r["n_transactions"]), "n": num(r["n_customers"])}
    for r in rows("category_summary.csv")[:25]
])
dump("clusters.json", [{k: (v if k == "label" else num(v)) for k, v in r.items()} for r in rows("cluster_profiles.csv")])

random.seed(7)
scatter = rows("cluster_scatter.csv")
random.shuffle(scatter)
dump("scatter.json", [[round(float(r["pca_x"]), 3), round(float(r["pca_y"]), 3), int(r["cluster"])] for r in scatter[:1800]])

dump("rules.json", [
    {"a": r["antecedent"], "c": r["consequent"], "conf": num(r["confidence"]), "lift": num(r["lift"]), "sup": num(r["support"])}
    for r in rows("association_rules.csv")
])

prod = json.loads((SRC / "product_recommendations.json").read_text())
by_product = {}
for r in prod:
    by_product.setdefault(r["product_id"], []).append({"p": r["recommended"], "conf": r["confidence"], "lift": r["lift"]})
dump("product_recs.json", by_product)

cust = json.loads((SRC / "customer_recommendations.json").read_text())
sample = []
for r in cust:
    recs = [x.strip() for x in r["recommended_products"].split(", ") if x.strip()]
    if not recs:
        continue
    bought = [x.strip() for x in r["bought_products"].split(", ") if x.strip() and not x.startswith("CATEGORIA")]
    sample.append({"id": r["customer_id"], "tx": int(r["n_tx"]), "bought": bought[:14], "recs": recs})
    if len(sample) == 60:
        break
dump("customer_recs.json", sample)

print("ok", sorted(p.name for p in OUT.iterdir()))
