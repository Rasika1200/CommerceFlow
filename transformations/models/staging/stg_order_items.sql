-- One row per order line. item_price is the line amount (unit price x quantity).
SELECT
    {{ generate_surrogate_key(['order_id', 'order_item_id']) }} as order_item_key,
    cast(order_id as varchar) as order_id,
    cast(order_item_id as integer) as order_item_id,
    cast(product_id as varchar) as product_id,
    cast(coalesce(seller_id, 'store') as varchar) as seller_id,
    cast(coalesce(quantity, 1) as integer) as quantity,
    cast(unit_price as numeric(12,2)) as unit_price,
    cast(shipping_limit_at as timestamp) as shipping_limit_at,
    cast(unit_price * coalesce(quantity, 1) as numeric(12,2)) as item_price,
    cast(coalesce(freight_value, 0) as numeric(12,2)) as freight_value,
    cast(unit_price * coalesce(quantity, 1) + coalesce(freight_value, 0) as numeric(12,2)) as total_item_cost,
    _ingested_at,
    _run_id
FROM {{ source('raw_data', 'order_items') }}
