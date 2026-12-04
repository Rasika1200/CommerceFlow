-- Calendar dimension spanning the full order history (derived from the data,
-- padded to whole years so estimated delivery dates also resolve; stores without
-- promised dates use the last purchase date).
WITH bounds AS (
    SELECT
        cast(date_trunc('year', min(order_purchase_at)) as date) AS start_day,
        cast({{ dbt.dateadd('day', -1, dbt.dateadd('year', 1, "date_trunc('year', coalesce(max(order_estimated_delivery_at), max(order_purchase_at)))")) }} as date) AS end_day
    FROM {{ ref('stg_orders') }}
),
date_range AS (
    {{ day_series('(SELECT start_day FROM bounds)', '(SELECT end_day FROM bounds)') }}
)
SELECT
    {{ date_key('date_day') }} as date_key,
    date_day,
    extract(year from date_day) as year,
    extract(quarter from date_day) as quarter,
    extract(month from date_day) as month,
    {{ month_name('date_day') }} as month_name,
    extract(day from date_day) as day_of_month,
    extract(dayofweek from date_day) as day_of_week,
    {{ day_name('date_day') }} as day_name,
    extract(dayofweek from date_day) IN (0, 6) as is_weekend,
    {{ year_month('date_day') }} as year_month
FROM date_range
