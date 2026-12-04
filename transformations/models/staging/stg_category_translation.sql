SELECT
    lower(trim(category)) as category_name_pt,
    lower(trim(category_en)) as category_name_en
FROM {{ source('raw_data', 'category_translations') }}
