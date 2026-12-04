"""Olist headline numbers, monthly trend and review distribution, from the dbt marts."""

import duckdb
from _repo import emit, store

cfg = store("configs/olist.yml")
c = duckdb.connect(cfg.duckdb_path, read_only=True)
q = lambda sql: c.execute(sql).df()  # noqa: E731

kpi = q("""
    SELECT count(*) AS orders,
           count(*) FILTER (WHERE order_status = 'delivered') AS delivered,
           sum(total_payment_amount) FILTER (WHERE order_status = 'delivered') AS revenue,
           avg(is_on_time_delivery::INT) FILTER (WHERE is_on_time_delivery IS NOT NULL) AS on_time_rate,
           median(delivery_duration_days) FILTER (WHERE order_status = 'delivered') AS median_days,
           strftime(min(order_purchase_at), '%Y-%m-%d') AS first_day,
           strftime(max(order_purchase_at), '%Y-%m-%d') AS last_day
    FROM main_marts.fact_orders""").iloc[0].to_dict()
kpi["sellers"] = int(c.execute("SELECT count(*) FROM main_marts.dim_sellers").fetchone()[0])
kpi["customers"] = int(c.execute("SELECT count(*) FROM main_marts.dim_customers").fetchone()[0])

monthly = q("""
    SELECT strftime(date_trunc('month', order_purchase_at), '%Y-%m-%d') AS month,
           count(*) AS orders,
           avg((NOT is_on_time_delivery)::INT) FILTER (WHERE is_on_time_delivery IS NOT NULL) AS late_rate
    FROM main_marts.fact_orders
    WHERE order_purchase_at >= '2017-01-01' AND order_purchase_at < '2018-09-01'
    GROUP BY 1 ORDER BY 1""")

reviews = q("""
    SELECT CASE WHEN is_on_time_delivery THEN 'On time' ELSE 'Late' END AS delivery,
           round(avg_review_score)::INT AS stars, count(*) AS orders
    FROM main_marts.fact_orders
    WHERE order_status = 'delivered' AND is_on_time_delivery IS NOT NULL AND avg_review_score IS NOT NULL
    GROUP BY 1, 2""")
reviews["share"] = reviews.orders / reviews.groupby("delivery").orders.transform("sum")

emit({"kpi": kpi, "monthly": monthly.to_dict(orient="records"), "reviews": reviews.to_dict(orient="records")})
