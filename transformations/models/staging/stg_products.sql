SELECT
    cast(product_id as varchar) as product_id,
    coalesce(lower(trim(category)), 'n/a') as product_category_name,
    cast(name_length as integer) as product_name_length,
    cast(description_length as integer) as product_description_length,
    cast(photos_qty as integer) as product_photos_qty,
    cast(weight_g as numeric(10,2)) as weight_g,
    cast(length_cm as numeric(10,2)) as length_cm,
    cast(height_cm as numeric(10,2)) as height_cm,
    cast(width_cm as numeric(10,2)) as width_cm,
    _ingested_at,
    _run_id
FROM {{ source('raw_data', 'products') }}
