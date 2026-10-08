WITH sellers AS (
    SELECT * FROM {{ ref('stg_sellers') }}
),
seller_stats AS (
    SELECT
        seller_id,
        count(order_item_key) as total_items_sold,
        sum(item_price) as total_sales_volume
    FROM {{ ref('stg_order_items') }}
    GROUP BY seller_id
)

SELECT
    {{ generate_surrogate_key(['s.seller_id']) }} as seller_key,
    s.seller_id,
    s.seller_zip_code_prefix,
    s.seller_city,
    s.seller_state,
    coalesce(st.total_items_sold, 0) as total_items_sold,
    coalesce(st.total_sales_volume, 0.0) as total_sales_volume,
    s._ingested_at,
    s._run_id
FROM sellers s
LEFT JOIN seller_stats st ON s.seller_id = st.seller_id
