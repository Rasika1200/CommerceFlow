"""
CommerceFlow benchmarks on the real Olist dataset.

A. End-to-end pipeline: wall time and throughput (rows/sec) for ingest + validate +
   land + dbt models + snapshot + 51 dbt tests, median of N runs.
B. Query latency: the same business question answered from raw staging tables
   (multi-table joins at query time) vs. from the dbt marts. Each pair is checked
   to return identical results before it is timed, so the comparison is fair.

Usage: PYTHONPATH=. python benchmarks/benchmark_pipeline.py [--runs 3]
"""

import argparse
import json
import os
import statistics
import time

import duckdb

from commerceflow.config import warehouse_path
from orchestration.runner import PipelineOrchestrator

DB = warehouse_path()
RESULTS_DIR = "./benchmarks/results"

QUERIES = [
    (
        "Monthly delivered revenue",
        """SELECT strftime(o.order_purchase_at, '%Y-%m') AS ym, round(coalesce(sum(p.payment_value), 0), 2) AS rev
           FROM main_staging.stg_orders o LEFT JOIN main_staging.stg_payments p USING (order_id)
           WHERE o.order_status = 'delivered' GROUP BY 1 ORDER BY 1""",
        """SELECT strftime(order_purchase_at, '%Y-%m') AS ym, round(sum(total_payment_amount), 2) AS rev
           FROM main_marts.fact_orders
           WHERE order_status = 'delivered' GROUP BY 1 ORDER BY 1""",
    ),
    (
        "Repeat-customer rate",
        """SELECT round(avg((n > 1)::INT), 6) FROM (
               SELECT c.customer_unique_id, count(DISTINCT o.order_id) AS n
               FROM main_staging.stg_customers c
               LEFT JOIN main_staging.stg_orders o ON c.customer_id = o.customer_id
               GROUP BY 1)""",
        "SELECT round(avg((total_orders_placed > 1)::INT), 6) FROM main_marts.dim_customers",
    ),
    (
        "Units sold by category (top 10)",
        """SELECT coalesce(t.category_name_en, replace(p.product_category_name, '_', ' ')) AS cat, count(*) AS units
           FROM main_staging.stg_order_items i
           JOIN main_staging.stg_products p USING (product_id)
           LEFT JOIN main_staging.stg_category_translation t ON p.product_category_name = t.category_name_pt
           GROUP BY 1 ORDER BY units DESC, cat LIMIT 10""",
        """SELECT category_name_en AS cat, sum(total_units_sold) AS units FROM main_marts.dim_products
           GROUP BY 1 ORDER BY units DESC, cat LIMIT 10""",
    ),
]


def time_query(conn, sql, reps=20):
    conn.execute(sql).fetchall()  # warm-up
    samples = []
    for _ in range(reps):
        t = time.perf_counter()
        conn.execute(sql).fetchall()
        samples.append((time.perf_counter() - t) * 1000)
    return round(statistics.median(samples), 3)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", type=int, default=3)
    args = ap.parse_args()
    os.makedirs(RESULTS_DIR, exist_ok=True)
    report = {}

    print(f"[A] End-to-end pipeline, {args.runs} runs on the full Olist dataset ...")
    durations, rows = [], 0
    for i in range(args.runs):
        m = PipelineOrchestrator().run_pipeline()
        assert m["status"] == "SUCCESS", m.get("error")
        durations.append(m["total_duration_sec"])
        rows = m["records_processed"]
        print(f"    run {i + 1}: {m['total_duration_sec']:.2f}s")
    med = statistics.median(durations)
    report["pipeline"] = {
        "runs": args.runs,
        "rows_processed": rows,
        "median_duration_sec": round(med, 2),
        "rows_per_sec": int(rows / med),
    }
    print(f"    median {med:.2f}s for {rows:,} rows -> {int(rows / med):,} rows/sec")

    print("[B] Query latency: staging joins vs dbt marts (median of 20) ...")
    conn = duckdb.connect(DB, read_only=True)
    report["queries"] = []
    for name, raw_sql, mart_sql in QUERIES:
        raw_res, mart_res = conn.execute(raw_sql).fetchall(), conn.execute(mart_sql).fetchall()
        assert raw_res == mart_res, f"'{name}': staging and marts disagree"
        raw_ms, mart_ms = time_query(conn, raw_sql), time_query(conn, mart_sql)
        report["queries"].append({"query": name, "staging_ms": raw_ms, "marts_ms": mart_ms,
                                  "speedup": round(raw_ms / mart_ms, 1), "results_match": True})
        print(f"    {name:<34} staging {raw_ms:>7.2f} ms | marts {mart_ms:>6.2f} ms | {raw_ms / mart_ms:.1f}x")
    conn.close()

    path = os.path.join(RESULTS_DIR, "benchmark_report.json")
    with open(path, "w") as f:
        json.dump(report, f, indent=2)
    print(f"Saved {path}")


if __name__ == "__main__":
    main()
