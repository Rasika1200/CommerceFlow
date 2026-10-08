WITH raw_products AS (
    SELECT * FROM {{ source('raw_data', 'olist_products_dataset') }}
)
SELECT
    cast(product_id as varchar) as product_id,
    coalesce(lower(trim(product_category_name)), 'n/a') as product_category_name,
    cast(product_name_lenght as integer) as product_name_length,
    cast(product_description_lenght as integer) as product_description_length,
    cast(product_photos_qty as integer) as product_photos_qty,
    cast(product_weight_g as numeric(10,2)) as weight_g,
    cast(product_length_cm as numeric(10,2)) as length_cm,
    cast(product_height_cm as numeric(10,2)) as height_cm,
    cast(product_width_cm as numeric(10,2)) as width_cm,
    _ingested_at,
    _run_id
FROM raw_products
