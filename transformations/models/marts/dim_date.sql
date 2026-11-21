-- Calendar dimension spanning the full order history (derived from the data,
-- padded to whole years so estimated delivery dates also resolve).
WITH bounds AS (
    SELECT
        date_trunc('year', min(order_purchase_at))::date AS start_day,
        (date_trunc('year', max(order_estimated_delivery_at)) + INTERVAL 1 YEAR - INTERVAL 1 DAY)::date AS end_day
    FROM {{ ref('stg_orders') }}
),
date_range AS (
    SELECT cast(d AS date) AS date_day
    FROM bounds, generate_series(bounds.start_day, bounds.end_day, INTERVAL 1 DAY) AS t(d)
)
SELECT
    cast(strftime(date_day, '%Y%m%d') as integer) as date_key,
    date_day,
    extract(year from date_day) as year,
    extract(quarter from date_day) as quarter,
    extract(month from date_day) as month,
    strftime(date_day, '%B') as month_name,
    extract(day from date_day) as day_of_month,
    extract(dayofweek from date_day) as day_of_week,
    strftime(date_day, '%A') as day_name,
    extract(dayofweek from date_day) IN (0, 6) as is_weekend,
    strftime(date_day, '%Y-%m') as year_month
FROM date_range
