SELECT
    cast(order_id as varchar) as order_id,
    cast(customer_id as varchar) as customer_id,
    lower(trim(order_status)) as order_status,
    cast(purchased_at as timestamp) as order_purchase_at,
    cast(approved_at as timestamp) as order_approved_at,
    cast(shipped_at as timestamp) as order_delivered_carrier_at,
    cast(delivered_at as timestamp) as order_delivered_customer_at,
    cast(estimated_delivery_at as timestamp) as order_estimated_delivery_at,
    _ingested_at,
    _run_id
FROM {{ source('raw_data', 'orders') }}
