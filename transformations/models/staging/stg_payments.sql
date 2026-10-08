WITH raw_payments AS (
    SELECT * FROM {{ source('raw_data', 'olist_order_payments_dataset') }}
)
SELECT
    {{ generate_surrogate_key(['order_id', 'payment_sequential']) }} as payment_key,
    cast(order_id as varchar) as order_id,
    cast(payment_sequential as integer) as payment_sequential,
    lower(trim(payment_type)) as payment_type,
    cast(payment_installments as integer) as payment_installments,
    cast(payment_value as numeric(12,2)) as payment_value,
    _ingested_at,
    _run_id
FROM raw_payments
