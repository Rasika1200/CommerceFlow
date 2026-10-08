WITH products AS (
    SELECT * FROM {{ ref('stg_products') }}
),
trans AS (
    SELECT * FROM {{ ref('stg_category_translation') }}
),
item_stats AS (
    SELECT
        product_id,
        count(order_item_key) as total_units_sold,
        sum(item_price) as total_revenue_generated
    FROM {{ ref('stg_order_items') }}
    GROUP BY product_id
)

SELECT
    {{ generate_surrogate_key(['p.product_id']) }} as product_key,
    p.product_id,
    p.product_category_name as category_name_pt,
    coalesce(t.category_name_en, replace(p.product_category_name, '_', ' ')) as category_name_en,
    p.product_name_length,
    p.product_description_length,
    p.product_photos_qty,
    p.weight_g,
    p.length_cm,
    p.height_cm,
    p.width_cm,
    
    coalesce(s.total_units_sold, 0) as total_units_sold,
    coalesce(s.total_revenue_generated, 0.0) as total_revenue_generated,

    p._ingested_at,
    p._run_id
FROM products p
LEFT JOIN trans t ON p.product_category_name = t.category_name_pt
LEFT JOIN item_stats s ON p.product_id = s.product_id
