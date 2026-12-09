"""Crea la base olist y carga los CSV de Kaggle.

Uso, con el zip ya descomprimido en kaggle/:
    python scripts/load_mysql.py
"""

import os
import re
import sys
from pathlib import Path

import pandas as pd
from dotenv import load_dotenv
from sqlalchemy import create_engine, text

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.config import database_url, server_url

KAGGLE = ROOT / "kaggle"

TABLAS = {
    "olist_customers_dataset.csv": "customers",
    "olist_orders_dataset.csv": "orders",
    "olist_order_items_dataset.csv": "order_items",
    "olist_order_payments_dataset.csv": "order_payments",
    "olist_order_reviews_dataset.csv": "order_reviews",
    "olist_products_dataset.csv": "products",
    "olist_sellers_dataset.csv": "sellers",
    "olist_geolocation_dataset.csv": "geolocation",
    "product_category_name_translation.csv": "categoria_traduccion",
}

ESPERADO = {
    "customers": 99441,
    "orders": 99441,
    "order_items": 112650,
    "order_payments": 103886,
    "order_reviews": 99224,
    "products": 32951,
    "sellers": 3095,
    "geolocation": 1000163,
    "categoria_traduccion": 71,
}


def encontrar_csv(nombre: str) -> Path:
    if not KAGGLE.exists():
        raise SystemExit(
            f"No existe {KAGGLE}. Descomprime ahí el zip de Kaggle "
            "(Brazilian E-Commerce Public Dataset by Olist)."
        )
    encontrados = sorted(KAGGLE.rglob(nombre))
    if not encontrados:
        raise SystemExit(f"No encuentro {nombre} dentro de {KAGGLE}.")
    return encontrados[0]


def preparar_fechas(df: pd.DataFrame) -> pd.DataFrame:
    for columna in df.columns:
        if columna.endswith(("_date", "_timestamp", "_at")):
            df[columna] = pd.to_datetime(df[columna], errors="coerce")
    return df


def main() -> None:
    load_dotenv(ROOT / ".env")
    database = os.getenv("MYSQL_DATABASE", "olist")
    if not re.fullmatch(r"[A-Za-z0-9_]+", database):
        raise SystemExit("MYSQL_DATABASE solo puede tener letras, números y _.")
    servidor = create_engine(server_url())
    with servidor.connect() as conn:
        conn.execute(
            text(
                f"CREATE DATABASE IF NOT EXISTS `{database}` "
                "CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"
            )
        )
        conn.commit()
    print(f"base {database} lista")

    motor = create_engine(database_url())
    for archivo, tabla in TABLAS.items():
        ruta = encontrar_csv(archivo)
        df = preparar_fechas(pd.read_csv(ruta))
        df.to_sql(
            tabla,
            motor,
            if_exists="replace",
            index=False,
            chunksize=10000,
        )
        print(f"{tabla}: {len(df)} filas desde {ruta.name}")
        if len(df) != ESPERADO[tabla]:
            raise SystemExit(
                f"{tabla} tiene {len(df)} filas y el enunciado dice {ESPERADO[tabla]}."
            )

    with motor.connect() as conn:
        pedidos = conn.execute(text("SELECT COUNT(*) FROM orders")).scalar_one()
    if int(pedidos) != 99441:
        raise SystemExit(f"SELECT COUNT(*) FROM orders dio {pedidos}, no 99441.")
    print("carga OK: orders tiene 99441 filas.")


if __name__ == "__main__":
    main()
