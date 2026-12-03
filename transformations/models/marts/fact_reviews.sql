WITH reviews AS (
    SELECT * FROM {{ ref('stg_reviews') }}
),
orders AS (
    SELECT order_id, order_purchase_at FROM {{ ref('stg_orders') }}
)

SELECT
    {{ generate_surrogate_key(['r.review_id', 'r.order_id']) }} as review_key,
    r.review_id,
    r.order_id,
    {{ date_key('o.order_purchase_at') }} as order_date_key,
    r.review_score,
    r.review_title,
    r.review_comment,
    r.review_created_at,
    r.review_answered_at,
    {{ dbt.datediff('r.review_created_at', 'r.review_answered_at', 'hour') }} as review_response_time_hours,
    r._ingested_at,
    r._run_id
FROM reviews r
LEFT JOIN orders o ON r.order_id = o.order_id
