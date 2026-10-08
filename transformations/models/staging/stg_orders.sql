WITH raw_orders AS (
    SELECT * FROM {{ source('raw_data', 'olist_orders_dataset') }}
)
SELECT
    cast(order_id as varchar) as order_id,
    cast(customer_id as varchar) as customer_id,
    lower(trim(order_status)) as order_status,
    cast(order_purchase_timestamp as timestamp) as order_purchase_at,
    cast(nullif(order_approved_at, '') as timestamp) as order_approved_at,
    cast(nullif(order_delivered_carrier_date, '') as timestamp) as order_delivered_carrier_at,
    cast(nullif(order_delivered_customer_date, '') as timestamp) as order_delivered_customer_at,
    cast(order_estimated_delivery_date as timestamp) as order_estimated_delivery_at,
    _ingested_at,
    _run_id
FROM raw_orders
