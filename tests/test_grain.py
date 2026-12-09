"""Comprueba la validación de grano sin MySQL."""

import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.olist_ETL import validate_frames


def frames_ok():
    pedidos = pd.DataFrame(
        {
            "order_id": ["a", "b"],
            "facturacion": [10.0, 5.5],
        }
    )
    catalogo = pd.DataFrame(
        {
            "categoria": ["x", "y"],
            "anio": [2017, 2017],
            "customer_state": ["SP", "RJ"],
            "facturacion_productos": [8.0, 2.0],
        }
    )
    vendedores = pd.DataFrame(
        {
            "seller_id": ["s1", "s2"],
            "anio": [2017, 2018],
            "customer_state": ["SP", "SP"],
            "facturacion_productos": [4.0, 6.0],
        }
    )
    entregas = pd.DataFrame({"order_id": ["a"], "retraso": [1]})
    return {
        "clientes_actividad": pedidos,
        "catalogo_productos": catalogo,
        "vendedores": vendedores,
        "entregas_retrasos": entregas,
    }


def totals_ok():
    return {"orders": 2, "payments_sum": 15.5, "items_price": 10.0}


def test_acepta_un_grano_correcto():
    validate_frames(frames_ok(), totals_ok())


def test_rechaza_pagos_inflados():
    malos = frames_ok()
    malos["clientes_actividad"].loc[0, "facturacion"] = 99
    try:
        validate_frames(malos, totals_ok())
    except SystemExit as exc:
        assert "inflando" in str(exc)
        return
    raise AssertionError("debería haber cortado")


def test_rechaza_clave_duplicada():
    malos = frames_ok()
    malos["clientes_actividad"].loc[1, "order_id"] = "a"
    try:
        validate_frames(malos, totals_ok())
    except SystemExit as exc:
        assert "grano no se cumple" in str(exc)
        return
    raise AssertionError("debería haber cortado")


if __name__ == "__main__":
    test_acepta_un_grano_correcto()
    test_rechaza_pagos_inflados()
    test_rechaza_clave_duplicada()
    print("validación de grano OK")
