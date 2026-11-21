{% snapshot dim_customers_snapshot %}

{{
    config(
      target_schema='snapshots',
      unique_key='customer_unique_id',
      strategy='check',
      check_cols=['zip_code_prefix', 'customer_city', 'customer_state'],
    )
}}

-- SCD Type 2 history of where each customer lives. dbt adds dbt_valid_from /
-- dbt_valid_to and closes the old row whenever the tracked location changes.
SELECT
    customer_unique_id,
    zip_code_prefix,
    customer_city,
    customer_state
FROM {{ ref('dim_customers') }}

{% endsnapshot %}
