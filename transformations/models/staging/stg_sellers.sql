SELECT
    cast(seller_id as varchar) as seller_id,
    cast(zip_code_prefix as varchar) as seller_zip_code_prefix,
    lower(trim(city)) as seller_city,
    upper(trim(state)) as seller_state,
    _ingested_at,
    _run_id
FROM {{ source('raw_data', 'sellers') }}
