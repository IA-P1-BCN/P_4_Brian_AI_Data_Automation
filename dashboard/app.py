"""Dashboard. Lee los CSV de output/. Solo el botón del ETL toca MySQL."""

import json
import sys
from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from plotly.subplots import make_subplots

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "output"
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.olist_ETL import run_etl

st.set_page_config(page_title="Olist — automatización", layout="wide")


@st.cache_data
def load_csv(name: str, mtime: float) -> pd.DataFrame:
    del mtime
    return pd.read_csv(OUTPUT / name)


def load(name: str) -> pd.DataFrame:
    path = OUTPUT / name
    if not path.exists():
        st.error(f"No está `{path.name}`. Desde la raíz del proyecto: `python main.py`")
        st.stop()
    return load_csv(name, path.stat().st_mtime)


def filtrar(df: pd.DataFrame, anios: list[int], estados: list[str]) -> pd.DataFrame:
    out = df
    if anios and "anio" in out.columns:
        out = out[out["anio"].isin(anios)]
    if estados and "customer_state" in out.columns:
        out = out[out["customer_state"].isin(estados)]
    return out


def reales(valor: float) -> str:
    return f"R$ {valor:,.0f}".replace(",", ".")


@st.cache_data
def load_estados() -> dict:
    return json.loads((ROOT / "dashboard" / "brazil_states.geojson").read_text(encoding="utf-8"))


pedidos = load("clientes_actividad.csv")
catalogo = load("catalogo_productos.csv")
vendedores = load("vendedores.csv")
entregas = load("entregas_retrasos.csv")

anios = sorted(int(a) for a in pedidos["anio"].dropna().unique())
estados = sorted(pedidos["customer_state"].dropna().unique())

st.title("Olist — pedidos, clientes y entregas")
st.caption(
    "Facturación = suma de pagos por pedido. No se mezcla con artículos ni reseñas, "
    "así que el total no se infla."
)

with st.sidebar:
    st.header("Filtros")
    anio_sel = st.multiselect("Año", anios, default=anios)
    estado_sel = st.multiselect("Estado", estados, default=estados)
    st.divider()
    if st.button("Volver a ejecutar el ETL"):
        with st.spinner("Leyendo MySQL y validando el grano…"):
            try:
                run_etl()
            except SystemExit as exc:
                st.error(
                    str(exc)
                    or "El ETL se detuvo. Los CSV anteriores no se han sustituido."
                )
            else:
                st.cache_data.clear()
                st.rerun()

if not anio_sel or not estado_sel:
    st.warning("Elige al menos un año y un estado.")
    st.stop()

pedidos_f = filtrar(pedidos, anio_sel, estado_sel)
catalogo_f = filtrar(catalogo, anio_sel, estado_sel)
vendedores_f = filtrar(vendedores, anio_sel, estado_sel)
entregas_f = filtrar(entregas, anio_sel, estado_sel)

if pedidos_f.empty:
    st.warning("No hay pedidos con esos filtros.")
    st.stop()

facturacion = float(pedidos_f["facturacion"].sum())
n_pedidos = int(pedidos_f["order_id"].nunique())
ticket = facturacion / n_pedidos if n_pedidos else 0
pct_retraso = float(entregas_f["retraso"].mean() * 100) if not entregas_f.empty else 0.0

c1, c2, c3, c4 = st.columns(4)
c1.metric("Facturación", reales(facturacion))
c2.metric("Pedidos", f"{n_pedidos:,}".replace(",", "."))
c3.metric("Ticket medio", reales(ticket))
c4.metric("% entregas con retraso", f"{pct_retraso:.1f} %")

st.divider()

por_cliente = pedidos_f.groupby("customer_unique_id").size()
segmentos = (
    por_cliente.map(lambda n: "1 pedido" if n == 1 else "2 o más")
    .value_counts()
    .rename_axis("segmento")
    .reset_index(name="clientes")
)
fig_clientes = px.bar(
    segmentos,
    x="segmento",
    y="clientes",
    title="Clientes: compra única o recurrente",
    text="clientes",
)
fig_clientes.update_layout(xaxis_title="", yaxis_title="Clientes", showlegend=False)

if len(estado_sel) == 1:
    geo = (
        pedidos_f.groupby("customer_city", as_index=False)["facturacion"]
        .sum()
        .sort_values("facturacion", ascending=False)
        .head(15)
    )
    fig_geo = px.bar(
        geo,
        x="facturacion",
        y="customer_city",
        orientation="h",
        title=f"Facturación por ciudad ({estado_sel[0]})",
    )
    fig_geo.update_layout(yaxis={"categoryorder": "total ascending"}, xaxis_title="R$")
else:
    geo = (
        pedidos_f.groupby("customer_state", as_index=False)["facturacion"]
        .sum()
        .sort_values("facturacion", ascending=False)
    )
    fig_geo = px.bar(
        geo,
        x="customer_state",
        y="facturacion",
        title="Facturación por estado del cliente",
    )
    fig_geo.update_layout(xaxis_title="Estado", yaxis_title="R$")

tiempo = (
    pedidos_f.groupby("mes", as_index=False)
    .agg(pedidos=("order_id", "nunique"), facturacion=("facturacion", "sum"))
    .sort_values("mes")
)
fig_tiempo = make_subplots(specs=[[{"secondary_y": True}]])
fig_tiempo.add_trace(
    go.Bar(x=tiempo["mes"], y=tiempo["pedidos"], name="Pedidos"),
    secondary_y=False,
)
fig_tiempo.add_trace(
    go.Scatter(
        x=tiempo["mes"],
        y=tiempo["facturacion"],
        name="Facturación",
        mode="lines+markers",
    ),
    secondary_y=True,
)
fig_tiempo.update_layout(title="Pedidos y facturación por mes", xaxis_title="Mes")
fig_tiempo.update_yaxes(title_text="Pedidos", secondary_y=False)
fig_tiempo.update_yaxes(title_text="R$", secondary_y=True)

top_cat = (
    catalogo_f.groupby("categoria", as_index=False)["facturacion_productos"]
    .sum()
    .sort_values("facturacion_productos", ascending=False)
    .head(10)
)
fig_cat = px.bar(
    top_cat,
    x="facturacion_productos",
    y="categoria",
    orientation="h",
    title="Top 10 categorías por precio de artículo",
)
fig_cat.update_layout(
    yaxis={"categoryorder": "total ascending"},
    xaxis_title="R$ (precio, no pagos)",
    yaxis_title="",
)

por_estado = (
    pedidos_f.groupby("customer_state", as_index=False)["facturacion"]
    .sum()
)
fig_mapa = px.choropleth(
    por_estado,
    geojson=load_estados(),
    locations="customer_state",
    featureidkey="properties.sigla",
    color="facturacion",
    color_continuous_scale="Blues",
    labels={"facturacion": "Facturación (pagos)", "customer_state": "Estado"},
    title="Facturación por estado del cliente",
)
fig_mapa.update_geos(fitbounds="locations", visible=False)
fig_mapa.update_layout(margin={"r": 0, "t": 40, "l": 0, "b": 0})

izq, der = st.columns(2)
izq.plotly_chart(fig_clientes, use_container_width=True)
der.plotly_chart(fig_geo, use_container_width=True)
st.plotly_chart(fig_mapa, use_container_width=True)
izq, der = st.columns(2)
izq.plotly_chart(fig_tiempo, use_container_width=True)
der.plotly_chart(fig_cat, use_container_width=True)

st.subheader("Vendedores")
st.caption("Precio de artículo, no pagos. Un vendedor suma todas sus filas de estado y año.")
top_sellers = (
    vendedores_f.groupby(["seller_id", "seller_state"], as_index=False)
    .agg(
        facturacion_productos=("facturacion_productos", "sum"),
        n_pedidos=("n_pedidos", "sum"),
    )
    .sort_values("facturacion_productos", ascending=False)
    .head(15)
)
fig_sellers = px.bar(
    top_sellers,
    x="facturacion_productos",
    y="seller_id",
    orientation="h",
    hover_data=["seller_state", "n_pedidos"],
    title="Top 15 vendedores por precio de artículo",
)
fig_sellers.update_layout(
    yaxis={"categoryorder": "total ascending"},
    xaxis_title="R$ (precio, no pagos)",
    yaxis_title="",
    height=520,
)
st.plotly_chart(fig_sellers, use_container_width=True)

st.subheader("Resumen")
st.caption(
    "Pagos de los pedidos filtrados, no precio de artículo. "
    "Pulsa una columna para ordenar."
)
if len(estado_sel) == 1:
    resumen = pedidos_f.groupby(["customer_city", "anio"], as_index=False).agg(
        pedidos=("order_id", "nunique"),
        facturacion=("facturacion", "sum"),
    )
else:
    resumen = pedidos_f.groupby(["customer_state", "anio"], as_index=False).agg(
        pedidos=("order_id", "nunique"),
        facturacion=("facturacion", "sum"),
    )
resumen["ticket_medio"] = (resumen["facturacion"] / resumen["pedidos"]).round(2)
resumen = resumen.sort_values("facturacion", ascending=False)
st.dataframe(resumen, use_container_width=True, hide_index=True)
st.download_button(
    "Descargar resumen",
    resumen.to_csv(index=False).encode("utf-8"),
    file_name="resumen_olist.csv",
    mime="text/csv",
)
