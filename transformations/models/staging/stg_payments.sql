SELECT
    {{ generate_surrogate_key(['order_id', 'payment_sequential']) }} as payment_key,
    cast(order_id as varchar) as order_id,
    cast(coalesce(payment_sequential, 1) as integer) as payment_sequential,
    lower(trim(coalesce(payment_type, 'not_defined'))) as payment_type,
    cast(coalesce(installments, 1) as integer) as payment_installments,
    cast(amount as numeric(12,2)) as payment_value,
    _ingested_at,
    _run_id
FROM {{ source('raw_data', 'payments') }}
