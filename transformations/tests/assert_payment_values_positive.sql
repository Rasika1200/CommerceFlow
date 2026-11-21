-- Test: payments must be non-negative, and zero-value payments are only valid
-- for vouchers or undefined payment types (9 such rows exist in the real Olist data)
SELECT
    payment_key,
    payment_type,
    payment_value
FROM {{ ref('fact_payments') }}
WHERE payment_value < 0
   OR (payment_value = 0 AND payment_type NOT IN ('voucher', 'not_defined'))
