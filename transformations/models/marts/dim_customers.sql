WITH customers AS (
    SELECT * FROM {{ ref('stg_customers') }}
),
metrics AS (
    SELECT * FROM {{ ref('int_customer_metrics') }}
)

SELECT
    {{ generate_surrogate_key(['c.customer_id']) }} as customer_key,
    c.customer_id,
    c.customer_unique_id,
    c.zip_code_prefix,
    c.customer_city,
    c.customer_state,
    
    coalesce(m.total_orders_placed, 0) as total_orders_placed,
    coalesce(m.total_delivered_orders, 0) as total_delivered_orders,
    coalesce(m.total_lifetime_spend, 0.0) as total_lifetime_spend,
    coalesce(m.average_order_value, 0.0) as average_order_value,
    m.first_order_at,
    m.most_recent_order_at,

    -- SCD Type 2 Attributes
    cast('2025-01-01 00:00:00' as timestamp) as effective_at,
    cast('9999-12-31 23:59:59' as timestamp) as expiration_at,
    True as is_current,

    c._ingested_at,
    c._run_id
FROM customers c
LEFT JOIN metrics m ON c.customer_unique_id = m.customer_unique_id
