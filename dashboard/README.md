# Dashboard

Lee los CSV de `output/`. No se conecta a MySQL.

```bash
streamlit run dashboard/app.py
```

Si falta un CSV, primero desde la raíz:

```bash
python main.py
```

Filtros en la barra lateral: año de compra y estado del cliente. Los cuatro KPIs salen del CSV de pedidos (facturación = pagos) y del CSV de entregas (porcentaje de retraso).

Al final hay una tabla resumen de esos pagos. Se ordena por columna y se descarga en CSV. No mezcla el precio de artículo.

El mapa pinta la facturación por estado con los mismos pagos, no con el precio de artículo.

En la barra lateral, «Volver a ejecutar el ETL» regenera los CSV. Si la validación de grano falla, los CSV anteriores se quedan.
