WITH raw_reviews AS (
    SELECT * FROM {{ source('raw_data', 'olist_order_reviews_dataset') }}
)
SELECT
    cast(review_id as varchar) as review_id,
    cast(order_id as varchar) as order_id,
    cast(review_score as integer) as review_score,
    nullif(trim(review_comment_title), '') as review_title,
    nullif(trim(review_comment_message), '') as review_comment,
    cast(review_creation_date as timestamp) as review_created_at,
    cast(nullif(review_answer_timestamp, '') as timestamp) as review_answered_at,
    _ingested_at,
    _run_id
FROM raw_reviews
