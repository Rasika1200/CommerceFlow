SELECT
    cast(customer_id as varchar) as customer_id,
    cast(coalesce(customer_unique_id, customer_id) as varchar) as customer_unique_id,
    cast(zip_code_prefix as varchar) as zip_code_prefix,
    lower(trim(city)) as customer_city,
    upper(trim(state)) as customer_state,
    _ingested_at,
    _run_id
FROM {{ source('raw_data', 'customers') }}
