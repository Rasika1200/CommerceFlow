WITH orders AS (
    SELECT * FROM {{ ref('stg_orders') }}
),
items_agg AS (
    SELECT
        order_id,
        count(order_item_id) as total_items,
        count(distinct seller_id) as total_sellers,
        sum(item_price) as gross_items_amount,
        sum(freight_value) as gross_freight_amount,
        sum(total_item_cost) as total_order_item_cost
    FROM {{ ref('stg_order_items') }}
    GROUP BY order_id
),
payments_agg AS (
    SELECT
        order_id,
        sum(payment_value) as total_payment_amount,
        max(payment_installments) as max_payment_installments
    FROM {{ ref('stg_payments') }}
    GROUP BY order_id
),
reviews_agg AS (
    SELECT
        order_id,
        avg(review_score) as avg_review_score,
        count(review_id) as review_count
    FROM {{ ref('stg_reviews') }}
    GROUP BY order_id
)

SELECT
    o.order_id,
    o.customer_id,
    o.order_status,
    o.order_purchase_at,
    o.order_approved_at,
    o.order_delivered_carrier_at,
    o.order_delivered_customer_at,
    o.order_estimated_delivery_at,
    
    -- Calculated delivery metrics
    {{ dbt.datediff('o.order_purchase_at', 'o.order_delivered_customer_at', 'day') }} as delivery_duration_days,
    {{ dbt.datediff('o.order_delivered_customer_at', 'o.order_estimated_delivery_at', 'day') }} as delivery_delay_vs_estimated_days,

    coalesce(i.total_items, 0) as total_items,
    coalesce(i.total_sellers, 0) as total_sellers,
    coalesce(i.gross_items_amount, 0.0) as gross_items_amount,
    coalesce(i.gross_freight_amount, 0.0) as gross_freight_amount,
    coalesce(i.total_order_item_cost, 0.0) as total_order_item_cost,

    coalesce(p.total_payment_amount, 0.0) as total_payment_amount,
    coalesce(p.max_payment_installments, 1) as max_payment_installments,

    r.avg_review_score,
    coalesce(r.review_count, 0) as review_count,

    o._ingested_at,
    o._run_id
FROM orders o
LEFT JOIN items_agg i ON o.order_id = i.order_id
LEFT JOIN payments_agg p ON o.order_id = p.order_id
LEFT JOIN reviews_agg r ON o.order_id = r.order_id
