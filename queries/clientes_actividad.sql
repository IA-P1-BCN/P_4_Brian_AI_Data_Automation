-- Grano: una fila = un pedido.
-- La facturación sale de order_payments agregada por order_id.
-- No se une a artículos ni reseñas sin agregar: si no, el pago se repetiría.

SELECT
    o.order_id,
    c.customer_unique_id,
    c.customer_state,
    c.customer_city,
    o.order_status,
    o.order_purchase_timestamp,
    YEAR(o.order_purchase_timestamp) AS anio,
    DATE_FORMAT(o.order_purchase_timestamp, '%Y-%m') AS mes,
    COALESCE(p.facturacion, 0) AS facturacion,
    COALESCE(p.n_pagos, 0) AS n_pagos,
    COALESCE(i.n_items, 0) AS n_items
FROM orders o
JOIN customers c ON c.customer_id = o.customer_id
LEFT JOIN (
    SELECT
        order_id,
        SUM(payment_value) AS facturacion,
        COUNT(*) AS n_pagos
    FROM order_payments
    GROUP BY order_id
) p ON p.order_id = o.order_id
LEFT JOIN (
    SELECT
        order_id,
        COUNT(*) AS n_items
    FROM order_items
    GROUP BY order_id
) i ON i.order_id = o.order_id
