import json
import os
import subprocess
import sys
from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

BASE_DIR = Path(__file__).parent
OUTPUT_LATEST = BASE_DIR / "output" / "latest"
DATA_RAW = BASE_DIR / "data" / "raw"

st.set_page_config(
    page_title="Supermercado Analytics",
    page_icon="🛒",
    layout="wide",
)

st.title("Analisis y Modelado Analitico de Transacciones de Supermercado")


def load_json(path: Path):
    if path.exists():
        with open(path) as f:
            return json.load(f)
    return None


def load_csv(path: Path) -> pd.DataFrame | None:
    if path.exists():
        return pd.read_csv(path)
    return None


def load_records(path: Path) -> pd.DataFrame | None:
    """Lee un JSON con orient='records' a DataFrame; None si no existe o esta vacio."""
    if path.exists():
        try:
            df = pd.read_json(path, orient="records")
            return df if not df.empty else None
        except ValueError:
            return None
    return None


def has_output() -> bool:
    return (OUTPUT_LATEST / "kpis.json").exists()


tab1, tab2, tab3, tab4, tab5 = st.tabs([
    "Resumen Ejecutivo",
    "Visualizaciones Analiticas",
    "Segmentacion de Clientes",
    "Recomendador",
    "Nuevos Datos",
])


# ── Tab 1: Resumen Ejecutivo ──────────────────────────────────────────────────
with tab1:
    st.header("Resumen Ejecutivo")

    if not has_output():
        st.warning("No hay resultados disponibles. Ejecuta el pipeline primero.")
        st.stop()

    kpis = load_json(OUTPUT_LATEST / "kpis.json")
    run_summary = load_json(OUTPUT_LATEST / "run_summary.json")
    quality = load_json(OUTPUT_LATEST / "quality_report.json")

    if run_summary:
        st.caption(f"Ultima corrida: {run_summary.get('run_timestamp', 'N/A')}  |  CSV: {run_summary.get('input_csv', 'N/A')}")

    if kpis:
        c1, c2, c3, c4, c5 = st.columns(5)
        c1.metric("Total Unidades", f"{kpis['total_units']:,.0f}")
        c2.metric("Transacciones", f"{kpis['n_transactions']:,}")
        c3.metric("Clientes", f"{kpis['n_customers']:,}")
        c4.metric("Productos", f"{kpis['n_products']:,}")
        c5.metric("Categorias", f"{kpis['n_categories']:,}")

    if quality:
        with st.expander("Calidad de datos"):
            q1, q2, q3 = st.columns(3)
            q1.metric("Filas entrada", f"{quality['input_rows']:,}")
            q2.metric("Filas validas", f"{quality['valid_rows']:,}")
            q3.metric("Descartadas", f"{quality['discarded_rows']:,} ({quality['discarded_pct']}%)")

    st.divider()
    col_l, col_r = st.columns(2)

    with col_l:
        st.subheader("Top 10 Productos por Unidades")
        top_prod = load_csv(OUTPUT_LATEST / "top_products.csv")
        if top_prod is not None and not top_prod.empty:
            fig = px.bar(
                top_prod,
                x="total_units",
                y="product_id",
                orientation="h",
                color="category",
                labels={"total_units": "Unidades", "product_id": "Producto"},
                height=420,
            )
            fig.update_layout(yaxis={"categoryorder": "total ascending"}, showlegend=True)
            st.plotly_chart(fig, use_container_width=True)

    with col_r:
        st.subheader("Top 10 Clientes por Transacciones")
        top_cust = load_csv(OUTPUT_LATEST / "top_customers.csv")
        if top_cust is not None and not top_cust.empty:
            fig = px.bar(
                top_cust,
                x="n_transactions",
                y="customer_id",
                orientation="h",
                color="total_units",
                color_continuous_scale="Blues",
                labels={"n_transactions": "Transacciones", "customer_id": "Cliente", "total_units": "Unidades"},
                height=420,
            )
            fig.update_layout(yaxis={"categoryorder": "total ascending"})
            st.plotly_chart(fig, use_container_width=True)

    st.divider()
    col_a, col_b = st.columns(2)

    with col_a:
        st.subheader("Distribucion por Categoria")
        cat_sum = load_csv(OUTPUT_LATEST / "category_summary.csv")
        if cat_sum is not None and not cat_sum.empty:
            # Con muchas categorias el pie es ilegible: top 12 + "Otras".
            pie_df = cat_sum.sort_values("total_units", ascending=False)
            if len(pie_df) > 12:
                top = pie_df.head(12).copy()
                otras = pd.DataFrame([{"category": "Otras", "total_units": pie_df["total_units"][12:].sum()}])
                pie_df = pd.concat([top, otras], ignore_index=True)
            fig = px.pie(
                pie_df,
                names="category",
                values="total_units",
                hole=0.35,
                height=380,
            )
            st.plotly_chart(fig, use_container_width=True)

    with col_b:
        st.subheader("Dias Pico de Compra (Top 10)")
        daily = load_csv(OUTPUT_LATEST / "daily_sales.csv")
        if daily is not None and not daily.empty:
            daily["date"] = pd.to_datetime(daily["date"])
            top_days = daily.nlargest(10, "n_transactions").sort_values("date")
            fig = px.bar(
                top_days,
                x="date",
                y="n_transactions",
                labels={"date": "Fecha", "n_transactions": "Transacciones"},
                height=380,
            )
            st.plotly_chart(fig, use_container_width=True)


# ── Tab 2: Visualizaciones Analiticas ─────────────────────────────────────────
with tab2:
    st.header("Visualizaciones Analiticas")

    if not has_output():
        st.warning("No hay resultados disponibles. Ejecuta el pipeline primero.")
        st.stop()

    # Serie de tiempo
    st.subheader("Serie de Tiempo: Unidades y Transacciones por Dia")
    daily = load_csv(OUTPUT_LATEST / "daily_sales.csv")
    if daily is not None and not daily.empty:
        daily["date"] = pd.to_datetime(daily["date"])
        daily = daily.sort_values("date")

        metric_choice = st.radio(
            "Metrica", ["total_units", "n_transactions"],
            format_func=lambda x: "Unidades" if x == "total_units" else "Transacciones",
            horizontal=True,
        )
        fig = px.line(
            daily,
            x="date",
            y=metric_choice,
            labels={"date": "Fecha", metric_choice: "Unidades" if metric_choice == "total_units" else "Transacciones"},
            height=350,
        )
        fig.update_traces(line_color="#1f77b4")
        st.plotly_chart(fig, use_container_width=True)

    st.divider()
    col1, col2 = st.columns(2)

    with col1:
        st.subheader("Actividad por Dia de Semana")
        dow = load_csv(OUTPUT_LATEST / "dow_activity.csv")
        if dow is not None and not dow.empty:
            day_names = {1: "Dom", 2: "Lun", 3: "Mar", 4: "Mie", 5: "Jue", 6: "Vie", 7: "Sab"}
            dow["dia"] = dow["day_of_week"].map(day_names)
            fig = px.bar(
                dow,
                x="dia",
                y="total_units",
                labels={"dia": "Dia", "total_units": "Unidades"},
                color="total_units",
                color_continuous_scale="Viridis",
                height=360,
            )
            st.plotly_chart(fig, use_container_width=True)

    with col2:
        st.subheader("Volumen por Categoria")
        cat_sum = load_csv(OUTPUT_LATEST / "category_summary.csv")
        if cat_sum is not None and not cat_sum.empty:
            # Top 20 categorias por volumen (evita cientos de barras ilegibles).
            cat_top = cat_sum.sort_values("total_units", ascending=False).head(20)
            fig = px.bar(
                cat_top.sort_values("total_units"),
                x="total_units",
                y="category",
                orientation="h",
                color="n_transactions",
                color_continuous_scale="Oranges",
                labels={"total_units": "Unidades", "category": "Categoria", "n_transactions": "Transacciones"},
                height=480,
            )
            st.plotly_chart(fig, use_container_width=True)

    st.divider()
    st.subheader("Boxplot: Distribucion de Metricas por Cliente")
    feat_parquet = OUTPUT_LATEST / "customer_features.parquet"
    if feat_parquet.exists():
        try:
            feat_df = pd.read_parquet(feat_parquet)
            metric_opts = {
                "total_units": "Unidades totales por cliente",
                "purchase_frequency": "Transacciones por cliente",
                "distinct_products": "Productos distintos por cliente",
                "avg_units_per_transaction": "Tamano medio de canasta",
            }
            avail = [m for m in metric_opts if m in feat_df.columns]
            metric = st.selectbox(
                "Metrica de cliente", avail,
                format_func=lambda m: metric_opts.get(m, m),
            )
            fig = px.box(
                feat_df,
                y=metric,
                points="outliers",
                labels={metric: metric_opts.get(metric, metric)},
                height=420,
            )
            st.plotly_chart(fig, use_container_width=True)
            st.caption(
                "Distribucion de la metrica entre todos los clientes; los puntos "
                "por encima del bigote superior son clientes atipicos (compradores "
                "muy intensos)."
            )
        except Exception as e:
            st.info(f"Boxplot no disponible: {e}")
    else:
        st.info("Ejecuta el pipeline para ver el boxplot.")

    st.divider()
    st.subheader("Heatmap: Correlacion entre Features de Cliente")
    feat_parquet = OUTPUT_LATEST / "customer_features.parquet"
    if feat_parquet.exists():
        try:
            feat_df = pd.read_parquet(feat_parquet)
            num_cols = [c for c in feat_df.select_dtypes("number").columns if c != "customer_id"]
            if len(num_cols) >= 2:
                corr = feat_df[num_cols].corr()
                fig = go.Figure(
                    data=go.Heatmap(
                        z=corr.values,
                        x=corr.columns.tolist(),
                        y=corr.index.tolist(),
                        colorscale="RdBu",
                        zmid=0,
                        text=corr.round(2).values,
                        texttemplate="%{text}",
                        showscale=True,
                    )
                )
                fig.update_layout(height=500, xaxis_tickangle=-40)
                st.plotly_chart(fig, use_container_width=True)
        except Exception as e:
            st.info(f"Heatmap no disponible: {e}")
    else:
        st.info("Ejecuta el pipeline para ver el heatmap de correlacion.")


# ── Tab 3: Segmentacion de Clientes ───────────────────────────────────────────
with tab3:
    st.header("Segmentacion de Clientes (K-Means)")

    clu_summary = load_json(OUTPUT_LATEST / "clustering_summary.json")
    scatter = load_csv(OUTPUT_LATEST / "cluster_scatter.csv")
    profiles = load_csv(OUTPUT_LATEST / "cluster_profiles.csv")

    if clu_summary is None or scatter is None:
        st.warning("No hay resultados de segmentacion. Ejecuta el pipeline primero.")
        st.stop()

    c1, c2, c3 = st.columns(3)
    c1.metric("K seleccionado", clu_summary.get("best_k", "N/A"))
    c2.metric("Silueta (best)", f"{clu_summary.get('best_silhouette', 0):.3f}")
    c3.metric("Clientes segmentados", f"{clu_summary.get('n_customers', 0):,}")
    st.caption(
        "El K se elige automaticamente por coeficiente de silueta entre los valores "
        f"evaluados: {', '.join(clu_summary.get('k_evaluated', []))}. "
        "Las features se escalan con StandardScaler antes de K-Means."
    )

    st.divider()
    col_l, col_r = st.columns([3, 2])

    with col_l:
        st.subheader("Proyeccion PCA 2D de los clusters")
        scatter["cluster"] = scatter["cluster"].astype(str)
        fig = px.scatter(
            scatter,
            x="pca_x", y="pca_y",
            color="cluster",
            hover_data=["customer_id", "label"],
            labels={"pca_x": "Componente 1", "pca_y": "Componente 2", "cluster": "Cluster"},
            height=460,
        )
        st.plotly_chart(fig, use_container_width=True)

    with col_r:
        st.subheader("Tamano de cada cluster")
        if profiles is not None and not profiles.empty:
            sizes = profiles.sort_values("cluster")
            fig = px.bar(
                sizes,
                x="cluster", y="n_customers",
                color="cluster",
                text="n_customers",
                labels={"cluster": "Cluster", "n_customers": "Clientes"},
                height=460,
            )
            fig.update_layout(showlegend=False)
            st.plotly_chart(fig, use_container_width=True)

    # Silueta por K
    sil = clu_summary.get("silhouette_by_k", {})
    if sil:
        st.subheader("Seleccion de K por coeficiente de silueta")
        sil_df = pd.DataFrame({"K": list(sil.keys()), "silhouette": list(sil.values())})
        fig = px.bar(
            sil_df, x="K", y="silhouette", text="silhouette",
            labels={"silhouette": "Silueta"}, height=300,
        )
        fig.update_traces(textposition="outside")
        st.plotly_chart(fig, use_container_width=True)

    st.divider()
    st.subheader("Perfil e interpretacion de cada cluster")
    if profiles is not None and not profiles.empty:
        st.dataframe(profiles, use_container_width=True, hide_index=True)
        st.caption(
            "Valores promedio (sin escalar) de cada grupo. La columna 'label' resume "
            "el comportamiento dominante de cada segmento."
        )


# ── Tab 4: Recomendador ───────────────────────────────────────────────────────
with tab4:
    st.header("Recomendador de Productos (FP-Growth)")

    rec_summary = load_json(OUTPUT_LATEST / "recommender_summary.json")
    rules = load_csv(OUTPUT_LATEST / "association_rules.csv")
    prod_recs = load_records(OUTPUT_LATEST / "product_recommendations.json")
    cust_recs = load_records(OUTPUT_LATEST / "customer_recommendations.json")

    if rec_summary is None:
        st.warning("No hay resultados del recomendador. Ejecuta el pipeline primero.")
        st.stop()

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Canastas", f"{rec_summary.get('n_baskets', 0):,}")
    c2.metric("Itemsets frecuentes", f"{rec_summary.get('n_frequent_itemsets', 0):,}")
    c3.metric("Reglas de asociacion", f"{rec_summary.get('n_rules', 0):,}")
    c4.metric("min_support / min_conf", f"{rec_summary.get('min_support')}/{rec_summary.get('min_confidence')}")

    if rec_summary.get("n_rules", 0) == 0:
        st.info(
            "FP-Growth no encontro reglas de asociacion con el soporte y la confianza "
            "configurados. Esto ocurre cuando las combinaciones de productos en las "
            "canastas son practicamente aleatorias (sin patrones de co-compra). "
            "Con un dataset que tenga afinidades reales entre productos apareceran "
            "reglas; tambien puedes reducir min_support / min_confidence en src/config.py. "
            "Las recomendaciones por cliente siguen disponibles abajo cuando existan reglas."
        )

    st.divider()
    modo = st.radio(
        "Tipo de recomendacion", ["Dado un producto", "Dado un cliente"],
        horizontal=True,
    )

    if modo == "Dado un producto":
        st.subheader("Productos que suelen comprarse junto al seleccionado")
        if prod_recs is not None and not prod_recs.empty:
            productos = sorted(prod_recs["product_id"].unique())
            sel = st.selectbox("Producto", productos)
            recs = prod_recs[prod_recs["product_id"] == sel].sort_values("lift", ascending=False)
            st.dataframe(
                recs[["recommended", "confidence", "lift"]].rename(
                    columns={"recommended": "Producto recomendado",
                             "confidence": "Confianza", "lift": "Lift"}
                ),
                use_container_width=True, hide_index=True,
            )
        else:
            st.info("No hay recomendaciones por producto disponibles (no se generaron reglas).")

    else:
        st.subheader("Productos sugeridos para un cliente")
        if cust_recs is not None and not cust_recs.empty:
            clientes = sorted(cust_recs["customer_id"].unique())
            sel = st.selectbox("Cliente", clientes)
            row = cust_recs[cust_recs["customer_id"] == sel].iloc[0]
            st.markdown(f"**Ya ha comprado:** {row.get('bought_products', '')}")
            rec_val = row.get("recommended_products", "")
            if isinstance(rec_val, str) and rec_val.strip():
                st.success(f"**Recomendado:** {rec_val}")
            else:
                st.info("Sin recomendaciones nuevas para este cliente (ya compra casi todo el catalogo o no hay reglas aplicables).")
        else:
            st.info("No hay recomendaciones por cliente disponibles.")

    st.divider()
    st.subheader("Principales reglas de asociacion (por lift)")
    if rules is not None and not rules.empty:
        show = rules.head(20).rename(columns={
            "antecedent": "Si compra", "consequent": "Tambien compra",
            "confidence": "Confianza", "lift": "Lift", "support": "Soporte",
        })
        st.dataframe(show, use_container_width=True, hide_index=True)
    else:
        st.info("No se generaron reglas de asociacion con los parametros actuales.")


# ── Tab 5: Nuevos Datos ───────────────────────────────────────────────────────
with tab5:
    st.header("Incorporar Nuevos Datos")
    st.markdown(
        "Sube un CSV de transacciones (columnas: `transaction_id`, `datetime`, "
        "`customer_id`, `product_id`, `category`, `quantity`, `store_id`). Al "
        "ejecutar, el pipeline regenera **todos** los resultados (KPIs, "
        "segmentacion y recomendaciones) y las demas pestañas reflejaran los "
        "nuevos datos."
    )

    run_summary = load_json(OUTPUT_LATEST / "run_summary.json")
    if run_summary:
        st.caption(
            f"Corrida actual: {run_summary.get('run_timestamp', 'N/A')}  |  "
            f"CSV: {run_summary.get('input_csv', 'N/A')}"
        )

    uploaded = st.file_uploader("Archivo CSV de transacciones", type=["csv"])

    if uploaded is not None:
        DATA_RAW.mkdir(parents=True, exist_ok=True)
        dest = DATA_RAW / uploaded.name
        if st.button(f"Ejecutar pipeline con '{uploaded.name}'", type="primary"):
            with open(dest, "wb") as f:
                f.write(uploaded.getbuffer())
            with st.spinner("Ejecutando pipeline PySpark... (puede tardar varios minutos)"):
                env = dict(os.environ, PYTHONPATH=str(BASE_DIR))
                proc = subprocess.run(
                    [sys.executable, "-m", "src.pipeline", str(dest)],
                    cwd=str(BASE_DIR), env=env,
                    capture_output=True, text=True,
                )
            if proc.returncode == 0:
                st.success("Pipeline completado. Los resultados se actualizaron.")
                new_summary = load_json(OUTPUT_LATEST / "run_summary.json")
                if new_summary and new_summary.get("kpis"):
                    k = new_summary["kpis"]
                    c1, c2, c3, c4, c5 = st.columns(5)
                    c1.metric("Total Unidades", f"{k['total_units']:,.0f}")
                    c2.metric("Transacciones", f"{k['n_transactions']:,}")
                    c3.metric("Clientes", f"{k['n_customers']:,}")
                    c4.metric("Productos", f"{k['n_products']:,}")
                    c5.metric("Categorias", f"{k['n_categories']:,}")
                st.info("Cambia de pestaña para ver las visualizaciones y modelos actualizados.")
                with st.expander("Log de ejecucion"):
                    st.code(proc.stdout[-4000:] or "(sin salida)")
            else:
                st.error(f"El pipeline fallo (codigo {proc.returncode}).")
                with st.expander("Detalle del error", expanded=True):
                    st.code((proc.stderr or proc.stdout)[-4000:])

    st.divider()
    st.caption(
        "Tambien puedes regenerar resultados desde la terminal: "
        "`./run_pipeline.sh ruta/a/tu.csv` (o `./run_pipeline.sh data/raw/DataSet` "
        "para el dataset crudo multi-archivo)."
    )
