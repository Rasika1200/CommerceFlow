WITH customers AS (
    SELECT * FROM {{ ref('stg_customers') }}
),
orders AS (
    SELECT * FROM {{ ref('int_order_details') }}
)

SELECT
    c.customer_unique_id,
    count(distinct o.order_id) as total_orders_placed,
    count(distinct case when o.order_status = 'delivered' then o.order_id end) as total_delivered_orders,
    sum(case when o.order_status = 'delivered' then o.total_payment_amount else 0 end) as total_lifetime_spend,
    avg(case when o.order_status = 'delivered' then o.total_payment_amount end) as average_order_value,
    min(o.order_purchase_at) as first_order_at,
    max(o.order_purchase_at) as most_recent_order_at,
    max(c.customer_city) as primary_city,
    max(c.customer_state) as primary_state
FROM customers c
LEFT JOIN orders o ON c.customer_id = o.customer_id
GROUP BY c.customer_unique_id
