WITH orders AS (
    SELECT * FROM {{ ref('fact_orders') }}
)

SELECT
    order_date_key,
    cast(order_purchase_at as date) as date_day,
    count(distinct order_id) as total_orders,
    count(distinct case when order_status = 'delivered' then order_id end) as total_delivered_orders,
    count(distinct case when order_status = 'canceled' then order_id end) as total_canceled_orders,
    
    sum(case when order_status = 'delivered' then gross_items_amount else 0 end) as gross_product_revenue,
    sum(case when order_status = 'delivered' then gross_freight_amount else 0 end) as gross_freight_revenue,
    sum(case when order_status = 'delivered' then total_payment_amount else 0 end) as total_gross_revenue,

    avg(case when order_status = 'delivered' then total_payment_amount end) as average_order_value,
    avg(case when order_status = 'delivered' then total_items end) as average_items_per_order,
    avg(case when order_status = 'delivered' then delivery_duration_days end) as avg_delivery_days
FROM orders
GROUP BY order_date_key, cast(order_purchase_at as date)
