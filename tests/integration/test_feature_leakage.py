"""
Leakage guard for the late-delivery features: recompute seller and route history by
brute force for a random sample of orders and check the mart matches exactly.
Only orders delivered strictly before the purchase timestamp may be counted.
"""

import os

import duckdb
import pytest

pytestmark = pytest.mark.skipif(not os.path.exists("./data/commerceflow.duckdb"), reason="warehouse not built")

BRUTE_FORCE = """
WITH f AS (SELECT * FROM main_ml.ml_order_features USING SAMPLE 300 ROWS (reservoir, 7)),
main AS (
    SELECT order_id, seller_id, seller_state FROM (
        SELECT i.order_id, i.seller_id, s.seller_state,
               row_number() OVER (PARTITION BY i.order_id ORDER BY i.item_price DESC, i.order_item_id) rn
        FROM main_staging.stg_order_items i JOIN main_staging.stg_sellers s USING (seller_id)) WHERE rn = 1
),
hist AS (
    SELECT m.seller_id, m.seller_state || '>' || c.customer_state AS route,
           o.order_delivered_customer_at AS delivered_at,
           (o.order_delivered_customer_at::date > o.order_estimated_delivery_at::date)::int AS late
    FROM main_staging.stg_orders o
    JOIN main_staging.stg_customers c USING (customer_id)
    JOIN main m USING (order_id)
    WHERE o.order_delivered_customer_at IS NOT NULL
)
SELECT f.order_id,
       f.seller_prior_delivered, f.route_prior_delivered, f.seller_prior_late_rate,
       (SELECT count(*) FROM hist h WHERE h.seller_id = m.seller_id AND h.delivered_at < f.order_purchase_at) AS bf_seller,
       (SELECT count(*) FROM hist h WHERE h.route = m.seller_state || '>' || f.customer_state
                                     AND h.delivered_at < f.order_purchase_at) AS bf_route,
       (SELECT avg(late) FROM hist h WHERE h.seller_id = m.seller_id AND h.delivered_at < f.order_purchase_at) AS bf_seller_late
FROM f JOIN main m USING (order_id)
"""


def test_history_features_only_use_the_past():
    with duckdb.connect("./data/commerceflow.duckdb", read_only=True) as c:
        df = c.execute(BRUTE_FORCE).df()
    assert len(df) == 300
    assert (df.seller_prior_delivered == df.bf_seller).all(), df[df.seller_prior_delivered != df.bf_seller].head()
    assert (df.route_prior_delivered == df.bf_route).all(), df[df.route_prior_delivered != df.bf_route].head()
    both = df.dropna(subset=["seller_prior_late_rate", "bf_seller_late"])
    assert ((both.seller_prior_late_rate - both.bf_seller_late).abs() < 1e-9).all()
