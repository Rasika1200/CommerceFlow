"""
Check that the dbt marts built on Snowflake match the ones built on DuckDB:
row counts for every mart plus key business totals, compared exactly.

Usage: PYTHONPATH=. python scripts/compare_warehouses.py
"""

import os
import sys

import duckdb

from scripts.load_to_snowflake import connect

MARTS = ["fact_orders", "fact_order_items", "fact_payments", "fact_reviews",
         "dim_customers", "dim_products", "dim_sellers", "dim_date",
         "agg_daily_revenue", "agg_customer_metrics"]
CHECKS = {
    "total payments (R$)": "SELECT round(sum(total_payment_amount), 2) FROM {s}.fact_orders",
    "delivered orders": "SELECT count(*) FROM {s}.fact_orders WHERE order_status = 'delivered'",
    "on-time deliveries": "SELECT count(*) FROM {s}.fact_orders WHERE is_on_time_delivery",
    "repeat customers": "SELECT count(*) FROM {s}.dim_customers WHERE total_orders_placed > 1",
    "date range": "SELECT min(date_key) || '-' || max(date_key) FROM {s}.dim_date",
}


def main() -> int:
    queries = {f"rows: {m}": f"SELECT count(*) FROM {{s}}.{m}" for m in MARTS} | CHECKS
    with duckdb.connect(os.getenv("DUCKDB_PATH", "./data/commerceflow.duckdb"), read_only=True) as d:
        local = {k: d.execute(q.format(s="main_marts")).fetchone()[0] for k, q in queries.items()}
    with connect() as conn, conn.cursor() as cur:
        cloud = {k: cur.execute(q.format(s="ANALYTICS_MARTS")).fetchone()[0] for k, q in queries.items()}

    bad = 0
    print(f"{'check':<32} {'DuckDB':>16} {'Snowflake':>16}")
    for k in queries:
        same = str(local[k]) == str(cloud[k]) or (
            isinstance(local[k], (int, float)) and abs(float(local[k]) - float(cloud[k])) < 0.005)
        bad += not same
        print(f"{k:<32} {str(local[k]):>16} {str(cloud[k]):>16}  {'ok' if same else 'MISMATCH'}")
    print("Snowflake marts match DuckDB." if not bad else f"{bad} mismatches.")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
