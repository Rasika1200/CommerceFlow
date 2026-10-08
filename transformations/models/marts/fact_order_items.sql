WITH order_items AS (
    SELECT * FROM {{ ref('stg_order_items') }}
),
orders AS (
    SELECT order_id, order_purchase_at, customer_id FROM {{ ref('stg_orders') }}
)

SELECT
    oi.order_item_key,
    oi.order_id,
    oi.order_item_id,
    oi.product_id,
    oi.seller_id,
    o.customer_id,
    cast(strftime(o.order_purchase_at, '%Y%m%d') as integer) as order_date_key,
    oi.shipping_limit_at,
    oi.item_price,
    oi.freight_value,
    oi.total_item_cost,
    oi._ingested_at,
    oi._run_id
FROM order_items oi
LEFT JOIN orders o ON oi.order_id = o.order_id
