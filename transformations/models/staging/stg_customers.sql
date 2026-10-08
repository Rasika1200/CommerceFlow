WITH raw_customers AS (
    SELECT * FROM {{ source('raw_data', 'olist_customers_dataset') }}
)
SELECT
    cast(customer_id as varchar) as customer_id,
    cast(customer_unique_id as varchar) as customer_unique_id,
    cast(customer_zip_code_prefix as varchar) as zip_code_prefix,
    lower(trim(customer_city)) as customer_city,
    upper(trim(customer_state)) as customer_state,
    _ingested_at,
    _run_id
FROM raw_customers
