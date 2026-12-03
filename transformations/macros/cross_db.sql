{#
  Cross-database helpers. The same dbt models run on DuckDB (local dev and CI) and on
  Snowflake. Each helper dispatches on the adapter, so models never contain
  warehouse-specific SQL directly.
#}

{# YYYYMMDD integer key for joining facts to dim_date #}
{% macro date_key(col) %}{{ return(adapter.dispatch('date_key')(col)) }}{% endmacro %}
{% macro default__date_key(col) %}cast(strftime({{ col }}, '%Y%m%d') as integer){% endmacro %}
{% macro snowflake__date_key(col) %}cast(to_char({{ col }}, 'YYYYMMDD') as integer){% endmacro %}

{# 'YYYY-MM' label #}
{% macro year_month(col) %}{{ return(adapter.dispatch('year_month')(col)) }}{% endmacro %}
{% macro default__year_month(col) %}strftime({{ col }}, '%Y-%m'){% endmacro %}
{% macro snowflake__year_month(col) %}to_char({{ col }}, 'YYYY-MM'){% endmacro %}

{# Full English month and weekday names #}
{% macro month_name(col) %}{{ return(adapter.dispatch('month_name')(col)) }}{% endmacro %}
{% macro default__month_name(col) %}strftime({{ col }}, '%B'){% endmacro %}
{% macro snowflake__month_name(col) %}to_char({{ col }}, 'MMMM'){% endmacro %}

{% macro day_name(col) %}{{ return(adapter.dispatch('day_name')(col)) }}{% endmacro %}
{% macro default__day_name(col) %}strftime({{ col }}, '%A'){% endmacro %}
{% macro snowflake__day_name(col) -%}
    decode(dayofweek({{ col }}), 0, 'Sunday', 1, 'Monday', 2, 'Tuesday', 3, 'Wednesday',
           4, 'Thursday', 5, 'Friday', 6, 'Saturday')
{%- endmacro %}

{# One row per calendar day from start_date to end_date inclusive, column date_day #}
{% macro day_series(start_date, end_date) %}{{ return(adapter.dispatch('day_series')(start_date, end_date)) }}{% endmacro %}
{% macro default__day_series(start_date, end_date) %}
    SELECT cast(d AS date) AS date_day
    FROM generate_series({{ start_date }}, {{ end_date }}, INTERVAL 1 DAY) AS t(d)
{% endmacro %}
{% macro snowflake__day_series(start_date, end_date) %}
    SELECT date_day FROM (
        SELECT dateadd(day, row_number() OVER (ORDER BY seq4()) - 1, {{ start_date }})::date AS date_day
        FROM table(generator(rowcount => 5000))
    )
    WHERE date_day <= {{ end_date }}
{% endmacro %}
