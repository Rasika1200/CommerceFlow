-- Test: Delivered date must be after purchase date
SELECT
    order_id,
    order_purchase_at,
    order_delivered_customer_at
FROM {{ ref('fact_orders') }}
WHERE order_delivered_customer_at < order_purchase_at
