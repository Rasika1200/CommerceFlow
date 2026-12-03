WITH order_details AS (
    SELECT * FROM {{ ref('int_order_details') }}
),
customers AS (
    SELECT * FROM {{ ref('stg_customers') }}
)

SELECT
    {{ generate_surrogate_key(['od.order_id']) }} as order_key,
    od.order_id,
    c.customer_unique_id,
    od.customer_id,
    {{ date_key('od.order_purchase_at') }} as order_date_key,
    od.order_status,
    od.order_purchase_at,
    od.order_approved_at,
    od.order_delivered_carrier_at,
    od.order_delivered_customer_at,
    od.order_estimated_delivery_at,
    
    od.delivery_duration_days,
    od.delivery_delay_vs_estimated_days,
    
    od.total_items,
    od.total_sellers,
    od.gross_items_amount,
    od.gross_freight_amount,
    od.total_order_item_cost,
    od.total_payment_amount,
    od.max_payment_installments,
    od.avg_review_score,
    
    CASE 
        WHEN od.order_status = 'delivered' AND od.delivery_delay_vs_estimated_days >= 0 THEN True
        WHEN od.order_status = 'delivered' AND od.delivery_delay_vs_estimated_days < 0 THEN False
        ELSE NULL
    END as is_on_time_delivery,

    od._ingested_at,
    od._run_id
FROM order_details od
LEFT JOIN customers c ON od.customer_id = c.customer_id
