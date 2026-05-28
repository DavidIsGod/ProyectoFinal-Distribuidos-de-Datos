"""Genera un CSV sintetico de transacciones de supermercado."""
import csv
import random
from datetime import datetime, timedelta
from pathlib import Path

random.seed(42)

CATEGORIES = ["Lacteos", "Granos", "Bebidas", "Carnes", "Frutas", "Verduras", "Limpieza", "Panaderia"]
PRODUCTS_BY_CAT = {
    "Lacteos": ["leche", "queso", "yogurt", "mantequilla"],
    "Granos": ["arroz", "frijoles", "lentejas", "avena"],
    "Bebidas": ["agua", "jugo", "refresco", "cerveza"],
    "Carnes": ["pollo", "res", "cerdo", "atun"],
    "Frutas": ["manzana", "banano", "naranja", "uva"],
    "Verduras": ["tomate", "cebolla", "papa", "zanahoria"],
    "Limpieza": ["jabon", "detergente", "cloro", "esponja"],
    "Panaderia": ["pan", "galletas", "pastel", "croissant"],
}
STORES = ["S001", "S002", "S003", "S004"]

N_CUSTOMERS = 500
N_TRANSACTIONS = 8000
START_DATE = datetime(2024, 1, 1)
END_DATE = datetime(2024, 12, 31)

customers = [f"C{i:04d}" for i in range(1, N_CUSTOMERS + 1)]
all_products = [(cat, prod) for cat, prods in PRODUCTS_BY_CAT.items() for prod in prods]

rows = []
for tid in range(1, N_TRANSACTIONS + 1):
    tx_id = f"TXN{tid:06d}"
    customer = random.choice(customers)
    dt = START_DATE + timedelta(seconds=random.randint(0, int((END_DATE - START_DATE).total_seconds())))
    store = random.choice(STORES)
    n_items = random.randint(1, 6)
    chosen = random.sample(all_products, min(n_items, len(all_products)))
    for cat, prod in chosen:
        qty = random.randint(1, 10)
        rows.append({
            "transaction_id": tx_id,
            "datetime": dt.strftime("%Y-%m-%d %H:%M:%S"),
            "customer_id": customer,
            "product_id": prod,
            "category": cat,
            "quantity": qty,
            "store_id": store,
        })

out = Path(__file__).parent / "data" / "raw" / "transacciones.csv"
out.parent.mkdir(parents=True, exist_ok=True)
with open(out, "w", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
    writer.writeheader()
    writer.writerows(rows)

print(f"Dataset generado: {out}  ({len(rows)} filas, {N_TRANSACTIONS} transacciones)")
