-- Customer dimension at the true customer grain.
-- Olist issues a new customer_id for every order; customer_unique_id identifies the
-- person, so this model has one row per customer_unique_id. Location attributes come
-- from the customer's most recent order. Location history (SCD Type 2) is tracked
-- by the dbt snapshot `dim_customers_snapshot`.
WITH customers AS (
    SELECT * FROM {{ ref('stg_customers') }}
),
orders AS (
    SELECT customer_id, order_purchase_at FROM {{ ref('stg_orders') }}
),
latest_location AS (
    SELECT
        c.customer_unique_id,
        c.zip_code_prefix,
        c.customer_city,
        c.customer_state,
        c._ingested_at,
        c._run_id,
        row_number() OVER (
            PARTITION BY c.customer_unique_id
            ORDER BY o.order_purchase_at DESC NULLS LAST, c.customer_id
        ) AS rn
    FROM customers c
    LEFT JOIN orders o ON c.customer_id = o.customer_id
),
metrics AS (
    SELECT * FROM {{ ref('int_customer_metrics') }}
)

SELECT
    {{ generate_surrogate_key(['l.customer_unique_id']) }} as customer_key,
    l.customer_unique_id,
    l.zip_code_prefix,
    l.customer_city,
    l.customer_state,
    coalesce(m.total_orders_placed, 0) as total_orders_placed,
    coalesce(m.total_delivered_orders, 0) as total_delivered_orders,
    coalesce(m.total_lifetime_spend, 0.0) as total_lifetime_spend,
    m.average_order_value,
    m.first_order_at,
    m.most_recent_order_at,
    l._ingested_at,
    l._run_id
FROM latest_location l
LEFT JOIN metrics m ON l.customer_unique_id = m.customer_unique_id
WHERE l.rn = 1
