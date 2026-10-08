-- Test: Order item costs must be >= 0
SELECT
    order_item_key,
    total_item_cost
FROM {{ ref('fact_order_items') }}
WHERE total_item_cost < 0
