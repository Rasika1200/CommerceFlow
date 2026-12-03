-- Order-level features for the late-delivery risk model.
-- Every feature is known when the order is approved (point-in-time correct):
-- seller and route history only use orders that were delivered BEFORE this
-- order was placed, so there is no leakage from the future.
-- Label: delivered after the estimated date, or still undelivered when the
-- dataset ends although the estimated date had already passed (right-censoring).
{{ config(materialized='table') }}

WITH orders AS (
    SELECT o.*, c.customer_state, c.customer_unique_id
    FROM {{ ref('stg_orders') }} o
    JOIN {{ ref('stg_customers') }} c USING (customer_id)
),
data_end AS (
    SELECT max(greatest(order_purchase_at, coalesce(order_delivered_customer_at, order_purchase_at))) AS ts
    FROM orders
),
items AS (
    SELECT i.*, p.product_category_name, s.seller_state,
           coalesce(p.weight_g, 0) AS weight_g,
           coalesce(p.length_cm * p.height_cm * p.width_cm, 0) AS volume_cm3,
           p.product_photos_qty, p.product_description_length
    FROM {{ ref('stg_order_items') }} i
    LEFT JOIN {{ ref('stg_products') }} p USING (product_id)
    LEFT JOIN {{ ref('stg_sellers') }} s USING (seller_id)
),
main_item AS (   -- the most expensive line decides main seller / category
    SELECT order_id, seller_id AS main_seller_id, seller_state AS main_seller_state,
           product_category_name AS main_category
    FROM (SELECT *, row_number() OVER (PARTITION BY order_id ORDER BY item_price DESC, order_item_id) AS rn FROM items)
    WHERE rn = 1
),
item_agg AS (
    SELECT order_id,
           sum(quantity) AS n_items,
           count(DISTINCT seller_id) AS n_sellers,
           count(DISTINCT product_id) AS n_products,
           sum(item_price) AS total_price,
           sum(freight_value) AS total_freight,
           sum(weight_g * quantity) AS total_weight_g,
           max(weight_g) AS max_item_weight_g,
           sum(volume_cm3 * quantity) AS total_volume_cm3,
           avg(product_photos_qty) AS avg_photos,
           min(shipping_limit_at) AS first_shipping_limit_at
    FROM items GROUP BY order_id
),
pay AS (
    SELECT order_id,
           max(payment_installments) AS max_installments,
           count(DISTINCT payment_type) AS n_payment_types,
           arg_max(payment_type, payment_value) AS main_payment_type
    FROM {{ ref('stg_payments') }} GROUP BY order_id
),
base AS (
    SELECT o.order_id, o.customer_unique_id, o.order_purchase_at, o.order_status,
           o.customer_state, m.main_seller_id, m.main_seller_state, m.main_category,
           o.order_estimated_delivery_at, o.order_delivered_customer_at, o.order_approved_at,
           o.order_delivered_carrier_at,
           ia.* EXCLUDE (order_id),
           p.max_installments, p.n_payment_types, p.main_payment_type,
           CASE
               WHEN o.order_delivered_customer_at IS NOT NULL
                   THEN (o.order_delivered_customer_at::date > o.order_estimated_delivery_at::date)::int
               WHEN o.order_status NOT IN ('canceled', 'unavailable')
                    AND o.order_estimated_delivery_at < (SELECT ts FROM data_end)
                   THEN 1
           END AS is_late
    FROM orders o
    JOIN main_item m USING (order_id)
    JOIN item_agg ia USING (order_id)
    LEFT JOIN pay p USING (order_id)
),
-- Point-in-time history: for each order, how many earlier orders of the same seller
-- (and the same seller-state -> customer-state route) were delivered before this
-- purchase, and how many of those were late. Done with one ordered window pass.
events AS (
    -- delivered orders become "known outcomes" at their delivery time
    SELECT main_seller_id AS seller_id, main_seller_state || '>' || customer_state AS route,
           order_delivered_customer_at AS ts, 0 AS is_query, is_late,
           date_diff('hour', order_purchase_at, order_delivered_customer_at) / 24.0 AS delivery_days,
           date_diff('hour', order_approved_at, order_delivered_carrier_at) / 24.0 AS handling_days,
           NULL::varchar AS order_id
    FROM base WHERE order_delivered_customer_at IS NOT NULL
    UNION ALL
    -- each order is a "query" at its purchase time
    SELECT main_seller_id, main_seller_state || '>' || customer_state,
           order_purchase_at, 1, NULL, NULL, NULL, order_id
    FROM base
),
seller_hist AS (
    SELECT order_id,
           sum(1 - is_query) OVER w AS seller_prior_delivered,
           sum(coalesce(is_late, 0)) OVER w AS seller_prior_late,
           avg(handling_days) OVER w AS seller_prior_avg_handling_days
    FROM events
    WINDOW w AS (PARTITION BY seller_id ORDER BY ts, is_query ROWS UNBOUNDED PRECEDING)
    QUALIFY is_query = 1
),
route_hist AS (
    SELECT order_id,
           sum(1 - is_query) OVER w AS route_prior_delivered,
           sum(coalesce(is_late, 0)) OVER w AS route_prior_late,
           avg(delivery_days) OVER w AS route_prior_avg_delivery_days,
           sum(1 - is_query) OVER w30 AS route_delivered_30d,
           sum(coalesce(is_late, 0)) OVER w30 AS route_late_30d
    FROM events
    WINDOW w AS (PARTITION BY route ORDER BY ts, is_query ROWS UNBOUNDED PRECEDING),
           w30 AS (PARTITION BY route ORDER BY ts RANGE BETWEEN INTERVAL 30 DAYS PRECEDING AND CURRENT ROW)
    QUALIFY is_query = 1
),
network_hist AS (
    -- network-wide share of deliveries in the last 30 days that arrived late
    SELECT order_id,
           sum(1 - is_query) OVER w30 AS network_delivered_30d,
           sum(coalesce(is_late, 0)) OVER w30 AS network_late_30d,
           avg(delivery_days) OVER w30 AS network_avg_delivery_days_30d
    FROM events
    WINDOW w30 AS (ORDER BY ts RANGE BETWEEN INTERVAL 30 DAYS PRECEDING AND CURRENT ROW)
    QUALIFY is_query = 1
)

SELECT
    b.order_id,
    b.customer_unique_id,
    b.order_purchase_at,
    b.is_late,
    -- timing
    date_diff('day', b.order_purchase_at, b.order_estimated_delivery_at) AS promised_days,
    date_diff('hour', b.order_purchase_at, b.first_shipping_limit_at) AS hours_to_shipping_limit,
    date_diff('minute', b.order_purchase_at, b.order_approved_at) / 60.0 AS approval_lag_hours,
    extract(dayofweek FROM b.order_purchase_at) AS purchase_dow,
    extract(hour FROM b.order_purchase_at) AS purchase_hour,
    -- geography
    b.customer_state,
    b.main_seller_state AS seller_state,
    (b.customer_state = b.main_seller_state)::int AS same_state,
    -- basket
    b.main_category,
    b.n_items, b.n_sellers, b.n_products,
    b.total_price, b.total_freight,
    b.total_freight / nullif(b.total_price, 0) AS freight_ratio,
    b.total_weight_g, b.max_item_weight_g, b.total_volume_cm3, b.avg_photos,
    -- payment
    b.max_installments, b.n_payment_types, b.main_payment_type,
    -- point-in-time history
    s.seller_prior_delivered,
    s.seller_prior_late / nullif(s.seller_prior_delivered, 0) AS seller_prior_late_rate,
    r.route_prior_delivered,
    r.route_prior_late / nullif(r.route_prior_delivered, 0) AS route_prior_late_rate,
    s.seller_prior_avg_handling_days,
    r.route_prior_avg_delivery_days,
    date_diff('day', b.order_purchase_at, b.order_estimated_delivery_at)
        - r.route_prior_avg_delivery_days AS promise_slack_days,
    r.route_late_30d / nullif(r.route_delivered_30d, 0) AS route_late_rate_30d,
    n.network_late_30d / nullif(n.network_delivered_30d, 0) AS network_late_rate_30d,
    n.network_avg_delivery_days_30d
FROM base b
JOIN seller_hist s USING (order_id)
JOIN route_hist r USING (order_id)
JOIN network_hist n USING (order_id)
WHERE b.is_late IS NOT NULL
