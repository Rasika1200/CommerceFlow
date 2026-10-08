{% snapshot dim_customers_snapshot %}

{{
    config(
      target_schema='snapshots',
      unique_key='customer_id',
      strategy='check',
      check_cols=['zip_code_prefix', 'customer_city', 'customer_state'],
    )
}}

SELECT
    customer_id,
    customer_unique_id,
    zip_code_prefix,
    customer_city,
    customer_state,
    _ingested_at
FROM {{ ref('stg_customers') }}

{% endsnapshot %}
