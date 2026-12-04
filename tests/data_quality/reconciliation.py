"""
Reconciliation across warehouse layers for the active store: validated raw (contract
tables) -> staging -> marts row counts, plus payment totals to the cent.

Usage: PYTHONPATH=. python tests/data_quality/reconciliation.py
"""

import json
from typing import Any

import duckdb

from commerceflow.config import warehouse_path

# (raw contract table, staging model, mart, how the mart's grain relates to raw)
LAYERS = [
    ("orders", "stg_orders", "fact_orders", "count(*)"),
    ("order_items", "stg_order_items", "fact_order_items", "count(*)"),
    ("products", "stg_products", "dim_products", "count(*)"),
    ("sellers", "stg_sellers", "dim_sellers", "count(*)"),
    # one mart row per person, so compare with distinct people in raw
    ("customers", "stg_customers", "dim_customers", "count(DISTINCT coalesce(customer_unique_id, customer_id))"),
]


def run_data_reconciliation(path: str | None = None) -> dict[str, Any]:
    conn = duckdb.connect(path or warehouse_path(), read_only=True)
    report = {"reconciliation": [], "status": "PASSED"}
    for raw, stg, mart, raw_measure in LAYERS:
        raw_n = conn.execute(f"SELECT {raw_measure} FROM raw.{raw}").fetchone()[0]
        stg_n = conn.execute(f"SELECT {raw_measure.replace('customer_unique_id, customer_id', 'customer_unique_id')} "
                             f"FROM main_staging.{stg}").fetchone()[0]
        mart_n = conn.execute(f"SELECT count(*) FROM main_marts.{mart}").fetchone()[0]
        ok = raw_n == stg_n == mart_n
        report["reconciliation"].append({"entity": raw, "raw_count": raw_n, "staging_count": stg_n,
                                         "marts_count": mart_n, "reconciled": ok})
        if not ok:
            report["status"] = "DISCREPANCY_DETECTED"

    raw_pay = float(conn.execute("SELECT coalesce(sum(round(amount, 2)), 0) FROM raw.payments").fetchone()[0])
    stg_pay = float(conn.execute("SELECT coalesce(sum(payment_value), 0) FROM main_staging.stg_payments").fetchone()[0])
    fact_pay = float(conn.execute("SELECT coalesce(sum(total_payment_amount), 0) FROM main_marts.fact_orders").fetchone()[0])
    report["monetary_reconciliation"] = {
        "raw_payment_sum": round(raw_pay, 2), "staging_payment_sum": round(stg_pay, 2),
        "fact_orders_payment_sum": round(fact_pay, 2), "diff": round(abs(raw_pay - fact_pay), 2),
    }
    if report["monetary_reconciliation"]["diff"] > 0.01:
        report["status"] = "DISCREPANCY_DETECTED"
    conn.close()
    return report


if __name__ == "__main__":
    rep = run_data_reconciliation()
    print("Reconciliation Status:", rep["status"])
    print(json.dumps(rep, indent=2))
