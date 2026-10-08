WITH raw_trans AS (
    SELECT * FROM {{ source('raw_data', 'product_category_name_translation') }}
)
SELECT
    lower(trim(product_category_name)) as category_name_pt,
    lower(trim(product_category_name_english)) as category_name_en
FROM raw_trans
