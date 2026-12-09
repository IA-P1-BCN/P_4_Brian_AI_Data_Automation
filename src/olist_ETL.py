"""ETL: lee las consultas, comprueba el grano y escribe los CSV."""

from pathlib import Path

import pandas as pd
from sqlalchemy import create_engine, text

from src.config import ROOT, database_url

QUERIES = ROOT / "queries"
OUTPUT = ROOT / "output"

DATASETS = (
    {
        "name": "clientes_actividad",
        "keys": ["order_id"],
        "grain": "un pedido",
    },
    {
        "name": "catalogo_productos",
        "keys": ["categoria", "anio", "customer_state"],
        "grain": "una categoría, un año y un estado del cliente",
    },
    {
        "name": "vendedores",
        "keys": ["seller_id", "anio", "customer_state"],
        "grain": "un vendedor, un año y un estado del cliente",
    },
    {
        "name": "entregas_retrasos",
        "keys": ["order_id"],
        "grain": "un pedido entregado",
    },
)


def _money(value) -> float:
    return round(float(value), 2)


def _assert_unique(df: pd.DataFrame, keys: list[str], name: str) -> None:
    duplicated = df.duplicated(keys)
    if duplicated.any():
        sample = df.loc[duplicated, keys].head(3).to_dict(orient="records")
        raise SystemExit(
            f"{name}: el grano no se cumple. "
            f"{int(duplicated.sum())} filas repetidas en {keys}. Ejemplo: {sample}"
        )


def validate_frames(frames: dict[str, pd.DataFrame], totals: dict) -> None:
    """Falla si una clave de grano se repite o si el dinero no cuadra con MySQL."""
    for spec in DATASETS:
        df = frames[spec["name"]]
        if df.empty:
            raise SystemExit(f"{spec['name']}: la consulta no devolvió filas.")
        missing = [key for key in spec["keys"] if key not in df.columns]
        if missing:
            raise SystemExit(f"{spec['name']}: faltan columnas {missing}.")
        _assert_unique(df, spec["keys"], spec["name"])

    pedidos = frames["clientes_actividad"]
    if len(pedidos) != totals["orders"]:
        raise SystemExit(
            f"clientes_actividad tiene {len(pedidos)} pedidos y orders tiene "
            f"{totals['orders']}. El grano 'un pedido' no cuadra."
        )
    facturacion = _money(pedidos["facturacion"].sum())
    pagos = _money(totals["payments_sum"])
    if facturacion != pagos:
        raise SystemExit(
            "La facturación del CSV de pedidos no coincide con "
            f"SUM(payment_value): CSV={facturacion} MySQL={pagos}. "
            "Hay un JOIN que está inflando los pagos."
        )

    precio_items = _money(totals["items_price"])
    for name in ("catalogo_productos", "vendedores"):
        precio = _money(frames[name]["facturacion_productos"].sum())
        if precio != precio_items:
            raise SystemExit(
                f"{name}: la suma de precios ({precio}) no coincide con "
                f"order_items ({precio_items})."
            )

    entregas = frames["entregas_retrasos"]
    if not entregas["retraso"].isin([0, 1]).all():
        raise SystemExit("entregas_retrasos: la columna retraso tiene valores que no son 0 o 1.")
    if not entregas["order_id"].isin(pedidos["order_id"]).all():
        raise SystemExit("entregas_retrasos: hay pedidos que no existen en orders.")


def _totals(conn) -> dict:
    orders = conn.execute(text("SELECT COUNT(*) FROM orders")).scalar_one()
    payments_sum = conn.execute(
        text("SELECT COALESCE(SUM(payment_value), 0) FROM order_payments")
    ).scalar_one()
    items_price = conn.execute(
        text("SELECT COALESCE(SUM(price), 0) FROM order_items")
    ).scalar_one()
    return {
        "orders": int(orders),
        "payments_sum": payments_sum,
        "items_price": items_price,
    }


def run_etl() -> None:
    engine = create_engine(database_url())
    frames: dict[str, pd.DataFrame] = {}
    try:
        with engine.connect() as conn:
            totals = _totals(conn)
            for spec in DATASETS:
                sql = (QUERIES / f"{spec['name']}.sql").read_text(encoding="utf-8")
                frames[spec["name"]] = pd.read_sql(text(sql), conn)
                print(f"leído {spec['name']}: {len(frames[spec['name']])} filas ({spec['grain']})")
            validate_frames(frames, totals)
    except SystemExit:
        raise
    except Exception as exc:
        raise SystemExit(
            "No se pudo leer MySQL. ¿Está el servicio en marcha y el .env bien? "
            f"Detalle: {exc}"
        ) from exc

    OUTPUT.mkdir(exist_ok=True)
    for name, df in frames.items():
        path = OUTPUT / f"{name}.csv"
        df.to_csv(path, index=False)
        print(f"escrito {path} ({len(df)} filas)")
    print("grano OK: sin duplicados y la facturación cuadra con los pagos.")
