WITH customers AS (
    SELECT * FROM {{ ref('dim_customers') }}
)

SELECT
    customer_state,
    count(distinct customer_unique_id) as total_unique_customers,
    sum(total_orders_placed) as aggregate_orders,
    sum(total_lifetime_spend) as aggregate_revenue,
    avg(total_lifetime_spend) as avg_customer_lifetime_value,
    count(case when total_orders_placed > 1 then customer_unique_id end) as repeat_customers,
    round(
        cast(count(case when total_orders_placed > 1 then customer_unique_id end) as float) / 
        nullif(count(distinct customer_unique_id), 0) * 100.0, 2
    ) as repeat_purchase_rate_pct
FROM customers
GROUP BY customer_state
