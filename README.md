# P_4_Brian_AI_Data_Automation

Pipeline de automatización sobre el marketplace brasileño Olist.

**Flujo:** MySQL → ETL en Python → CSV → dashboard en Streamlit.

Un comando regenera los CSV. El dashboard no toca la base: lee `output/`. Si cambian los datos, se vuelve a ejecutar el ETL y todo se actualiza.

El enunciado es el de Factoría F5 Madrid: [IA-project-data-automation](https://github.com/Factoria-F5-madrid/IA-project-data-automation). El dataset es el [Brazilian E-Commerce Public Dataset by Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce), licencia CC BY-NC-SA 4.0 (uso no comercial, con atribución a Olist).

## Grano

El grano es qué representa una fila. Antes de cada consulta, la frase es: *cada fila de este resultado es un/una…*

| Dataset | Cada fila es | Dinero |
| --- | --- | --- |
| `clientes_actividad` | un pedido | `SUM(payment_value)` por `order_id` |
| `catalogo_productos` | una categoría, un año y un estado del cliente | `SUM(price)` de `order_items` |
| `vendedores` | un vendedor, un año y un estado del cliente | `SUM(price)` de `order_items` |
| `entregas_retrasos` | un pedido entregado, con fecha real y estimada | no lleva dinero |

Un pedido puede tener varios artículos, varios pagos y varias reseñas. Si se hace `JOIN` de todo sin agregar antes, cada pago se cuenta varias veces y la facturación se infla (en Olist, alrededor de un 26%). Por eso los pagos se agregan **antes** de unirlos al pedido, y el ETL comprueba en cada ejecución que la suma del CSV coincide con `SUM(payment_value)`.

El precio de artículo no es la facturación de pagos. Un pedido puede pagarse a plazos o con más de un medio, y el flete va aparte. Por eso categorías y vendedores usan `price`, y los KPIs de arriba usan pagos.

## KPIs

Calculados sobre los pedidos que pasan los filtros del dashboard:

1. **Facturación** — suma de pagos de esos pedidos.
2. **Pedidos** — número de pedidos.
3. **Ticket medio** — facturación / pedidos.
4. **% de entregas con retraso** — entre los pedidos entregados con las dos fechas, los que llegaron después de la fecha estimada.

## Qué cubre el dashboard

- Clientes: compra única frente a recurrente.
- Geografía: facturación por estado. Si filtras un solo estado, pasa a ciudades.
- Tiempo: pedidos y facturación por mes.
- Vendedores y categorías: top categorías y top vendedores.
- Filtros: año y estado del cliente.
- Tabla resumen de pagos, ordenable y descargable.
- Mapa de Brasil con la facturación por estado.
- Botón para volver a ejecutar el ETL. Si el grano no cuadra, no sustituye los CSV.

`geolocation` se carga en MySQL porque forma parte del dataset, pero este dashboard no la usa.

## Instalación

Hace falta Python 3.11 o superior, MySQL en marcha y el zip de Kaggle descomprimido.

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

En `.env` va el usuario y la contraseña de MySQL. Ese archivo no se sube a Git.

Descomprime el zip en `kaggle/` (puede quedar en una subcarpeta; el script busca los CSV por nombre). Arranca MySQL si está parado:

```bash
sudo systemctl start mysql
```

Carga las 9 tablas y no sigue si `orders` no tiene 99.441 filas:

```bash
python scripts/load_mysql.py
```

## Uso

```bash
python main.py
streamlit run dashboard/app.py
```

`main.py` lee `queries/`, valida el grano y escribe cuatro CSV en `output/`. Si una comprobación falla, no deja el pipeline a medias: corta con un mensaje y no deberías fiarte de una ejecución anterior.

Comprobaciones de cada ejecución:

- ninguna clave de grano repetida;
- `clientes_actividad` tiene las mismas filas que `orders`;
- su facturación es igual a `SUM(payment_value)`;
- la suma de precios de categorías y de vendedores es igual a `SUM(price)` de `order_items`;
- cada entrega es un pedido que existe, y `retraso` solo vale 0 o 1.

## Estructura

```
├── main.py                 ejecuta el ETL
├── src/
│   ├── config.py           lee .env
│   └── olist_ETL.py        consultas, validación y CSV
├── queries/                una consulta por dataset
├── scripts/load_mysql.py   crea la base y carga Kaggle
├── output/                 CSV generados (no se versionan)
├── dashboard/app.py        Streamlit
├── requirements.txt
├── .env.example
└── .gitignore
```
