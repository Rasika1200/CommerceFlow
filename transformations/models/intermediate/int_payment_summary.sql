WITH payments AS (
    SELECT * FROM {{ ref('stg_payments') }}
)

SELECT
    order_id,
    sum(case when payment_type = 'credit_card' then payment_value else 0 end) as credit_card_amount,
    sum(case when payment_type = 'boleto' then payment_value else 0 end) as boleto_amount,
    sum(case when payment_type = 'voucher' then payment_value else 0 end) as voucher_amount,
    sum(case when payment_type = 'debit_card' then payment_value else 0 end) as debit_card_amount,
    sum(payment_value) as total_payment_value,
    count(payment_sequential) as total_payment_splits
FROM payments
GROUP BY order_id
