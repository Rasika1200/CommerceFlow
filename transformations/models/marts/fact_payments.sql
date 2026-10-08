WITH payments AS (
    SELECT * FROM {{ ref('stg_payments') }}
),
orders AS (
    SELECT order_id, order_purchase_at FROM {{ ref('stg_orders') }}
)

SELECT
    p.payment_key,
    p.order_id,
    cast(strftime(o.order_purchase_at, '%Y%m%d') as integer) as order_date_key,
    p.payment_sequential,
    p.payment_type,
    p.payment_installments,
    p.payment_value,
    p._ingested_at,
    p._run_id
FROM payments p
LEFT JOIN orders o ON p.order_id = o.order_id
