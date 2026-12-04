-- Grano: una fila = una categoría, un año y un estado del cliente.
-- El dinero aquí es precio de artículo (order_items.price), no payment_value.
-- Un pedido con dos categorías cuenta en las dos. No sumes n_pedidos entre
-- categorías y lo llames "pedidos totales".

SELECT
    categoria,
    anio,
    customer_state,
    COUNT(DISTINCT order_id) AS n_pedidos,
    COUNT(*) AS n_items,
    SUM(price) AS facturacion_productos,
    SUM(freight_value) AS flete
FROM (
    SELECT
        COALESCE(
            t.product_category_name_english,
            p.product_category_name,
            'sin_categoria'
        ) AS categoria,
        YEAR(o.order_purchase_timestamp) AS anio,
        c.customer_state,
        oi.order_id,
        oi.price,
        oi.freight_value
    FROM order_items oi
    JOIN orders o ON o.order_id = oi.order_id
    JOIN customers c ON c.customer_id = o.customer_id
    LEFT JOIN products p ON p.product_id = oi.product_id
    LEFT JOIN categoria_traduccion t
        ON t.product_category_name = p.product_category_name
) items
GROUP BY categoria, anio, customer_state
