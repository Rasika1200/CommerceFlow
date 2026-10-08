WITH date_range AS (
    SELECT 
        cast('2024-01-01' as date) + cast(i as integer) as date_day
    FROM range(0, 1461) as t(i)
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
    CASE WHEN extract(dayofweek from date_day) IN (0, 6) THEN True ELSE False END as is_weekend,
    cast(strftime(date_day, '%Y-%m') as varchar) as year_month
FROM date_range
