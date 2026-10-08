WITH raw_items AS (
    SELECT * FROM {{ source('raw_data', 'olist_order_items_dataset') }}
)
SELECT
    {{ generate_surrogate_key(['order_id', 'order_item_id']) }} as order_item_key,
    cast(order_id as varchar) as order_id,
    cast(order_item_id as integer) as order_item_id,
    cast(product_id as varchar) as product_id,
    cast(seller_id as varchar) as seller_id,
    cast(shipping_limit_date as timestamp) as shipping_limit_at,
    cast(price as numeric(12,2)) as item_price,
    cast(freight_value as numeric(12,2)) as freight_value,
    cast(price + freight_value as numeric(12,2)) as total_item_cost,
    _ingested_at,
    _run_id
FROM raw_items
