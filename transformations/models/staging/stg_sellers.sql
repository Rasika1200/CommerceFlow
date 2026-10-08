WITH raw_sellers AS (
    SELECT * FROM {{ source('raw_data', 'olist_sellers_dataset') }}
)
SELECT
    cast(seller_id as varchar) as seller_id,
    cast(seller_zip_code_prefix as varchar) as seller_zip_code_prefix,
    lower(trim(seller_city)) as seller_city,
    upper(trim(seller_state)) as seller_state,
    _ingested_at,
    _run_id
FROM raw_sellers
