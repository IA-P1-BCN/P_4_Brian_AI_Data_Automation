-- Grano: una fila = un pedido entregado, con fecha real y fecha estimada.
-- Retraso = la entrega al cliente fue después de la fecha estimada.
-- No incluye pedidos cancelados ni entregas sin alguna de las dos fechas.

SELECT
    o.order_id,
    c.customer_state,
    YEAR(o.order_purchase_timestamp) AS anio,
    DATE_FORMAT(o.order_purchase_timestamp, '%Y-%m') AS mes,
    o.order_purchase_timestamp,
    o.order_delivered_customer_date,
    o.order_estimated_delivery_date,
    DATEDIFF(
        o.order_delivered_customer_date,
        o.order_purchase_timestamp
    ) AS dias_entrega,
    DATEDIFF(
        o.order_delivered_customer_date,
        o.order_estimated_delivery_date
    ) AS dias_retraso,
    CASE
        WHEN o.order_delivered_customer_date > o.order_estimated_delivery_date
        THEN 1
        ELSE 0
    END AS retraso
FROM orders o
JOIN customers c ON c.customer_id = o.customer_id
WHERE o.order_status = 'delivered'
  AND o.order_delivered_customer_date IS NOT NULL
  AND o.order_estimated_delivery_date IS NOT NULL
