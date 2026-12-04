SELECT
    cast(review_id as varchar) as review_id,
    cast(order_id as varchar) as order_id,
    cast(score as integer) as review_score,
    nullif(trim(title), '') as review_title,
    nullif(trim(comment), '') as review_comment,
    cast(created_at as timestamp) as review_created_at,
    cast(answered_at as timestamp) as review_answered_at,
    _ingested_at,
    _run_id
FROM {{ source('raw_data', 'reviews') }}
