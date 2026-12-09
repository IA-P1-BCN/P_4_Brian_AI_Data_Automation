-- Grano: una fila = un vendedor, un año y un estado del cliente.
-- El dinero es price + contexto de flete en order_items, no payment_value.
-- El mismo vendedor puede salir varias veces (un estado de cliente distinto
-- por fila). Para el total de un vendedor hay que sumar sus filas.

SELECT
    seller_id,
    seller_state,
    seller_city,
    anio,
    customer_state,
    COUNT(DISTINCT order_id) AS n_pedidos,
    COUNT(*) AS n_items,
    SUM(price) AS facturacion_productos,
    SUM(freight_value) AS flete
FROM (
    SELECT
        s.seller_id,
        s.seller_state,
        s.seller_city,
        YEAR(o.order_purchase_timestamp) AS anio,
        c.customer_state,
        oi.order_id,
        oi.price,
        oi.freight_value
    FROM order_items oi
    JOIN sellers s ON s.seller_id = oi.seller_id
    JOIN orders o ON o.order_id = oi.order_id
    JOIN customers c ON c.customer_id = o.customer_id
) items
GROUP BY seller_id, seller_state, seller_city, anio, customer_state
