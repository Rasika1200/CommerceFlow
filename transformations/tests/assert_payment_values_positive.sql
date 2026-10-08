-- Test: Payment values must be > 0
SELECT
    payment_key,
    payment_value
FROM {{ ref('fact_payments') }}
WHERE payment_value <= 0
