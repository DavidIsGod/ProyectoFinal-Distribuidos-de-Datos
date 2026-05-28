import json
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


def has_output() -> bool:
    return (OUTPUT_LATEST / "kpis.json").exists()


tab1, tab2 = st.tabs(["Resumen Ejecutivo", "Visualizaciones Analiticas"])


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
            fig = px.pie(
                cat_sum,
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
            fig = px.bar(
                cat_sum.sort_values("total_units"),
                x="total_units",
                y="category",
                orientation="h",
                color="n_transactions",
                color_continuous_scale="Oranges",
                labels={"total_units": "Unidades", "category": "Categoria", "n_transactions": "Transacciones"},
                height=360,
            )
            st.plotly_chart(fig, use_container_width=True)

    st.divider()
    st.subheader("Boxplot: Distribucion de Unidades por Categoria")
    clean_parquet = OUTPUT_LATEST / "clean_data.parquet"
    if clean_parquet.exists():
        try:
            df_raw = pd.read_parquet(clean_parquet)
            n_cats = df_raw["category"].nunique()
            cats_available = sorted(df_raw["category"].unique())
            if n_cats > 20:
                selected_cats = st.multiselect("Seleccionar categorias", cats_available, default=cats_available[:10])
                df_box = df_raw[df_raw["category"].isin(selected_cats)]
            else:
                df_box = df_raw
            fig = px.box(
                df_box,
                x="category",
                y="quantity",
                labels={"category": "Categoria", "quantity": "Unidades"},
                height=420,
            )
            fig.update_layout(xaxis_tickangle=-30)
            st.plotly_chart(fig, use_container_width=True)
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
