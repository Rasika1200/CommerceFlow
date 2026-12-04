-- State-level customer metrics at the true customer grain (customer_unique_id).
-- Repeat customer = 2+ completed orders; the rate is among customers with at least one.
SELECT
    customer_state,
    count(*) as total_unique_customers,
    sum(total_orders_placed) as aggregate_orders,
    sum(total_lifetime_spend) as aggregate_revenue,
    avg(total_lifetime_spend) as avg_customer_lifetime_value,
    sum(case when total_delivered_orders > 1 then 1 else 0 end) as repeat_customers,
    round(sum(case when total_delivered_orders > 1 then 1 else 0 end) * 100.0
          / nullif(sum(case when total_delivered_orders > 0 then 1 else 0 end), 0), 2) as repeat_purchase_rate_pct
FROM {{ ref('dim_customers') }}
GROUP BY customer_state
