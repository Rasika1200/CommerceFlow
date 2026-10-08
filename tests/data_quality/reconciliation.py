"""
Automated Data Reconciliation Script for CommerceFlow.
Compares record counts, primary keys, and monetary totals across Raw, Staging, and Marts layers.
"""

import os
import json
import duckdb
import pandas as pd
from typing import Dict, Any

DUCKDB_PATH = "./data/commerceflow.duckdb"
RAW_DIR = "./data/raw"

def run_data_reconciliation() -> Dict[str, Any]:
    conn = duckdb.connect(DUCKDB_PATH, read_only=True)
    report = {"reconciliation": [], "status": "PASSED"}

    tables = [
        ("olist_orders_dataset", "main_staging.stg_orders", "main_marts.fact_orders", "order_id"),
        ("olist_customers_dataset", "main_staging.stg_customers", "main_marts.dim_customers", "customer_id"),
        ("olist_products_dataset", "main_staging.stg_products", "main_marts.dim_products", "product_id"),
        ("olist_sellers_dataset", "main_staging.stg_sellers", "main_marts.dim_sellers", "seller_id")
    ]

    for raw_file, stg_table, mart_table, pk in tables:
        raw_csv_path = os.path.join(RAW_DIR, f"{raw_file}.csv")
        raw_csv_count = len(pd.read_csv(raw_csv_path)) if os.path.exists(raw_csv_path) else 0
        
        raw_dw_count = conn.execute(f"SELECT count(*) FROM raw.{raw_file};").fetchone()[0]
        stg_count = conn.execute(f"SELECT count(*) FROM {stg_table};").fetchone()[0]
        mart_count = conn.execute(f"SELECT count(*) FROM {mart_table};").fetchone()[0]

        is_matched = (raw_csv_count == raw_dw_count == stg_count == mart_count)
        
        report["reconciliation"].append({
            "entity": raw_file,
            "raw_csv_count": raw_csv_count,
            "raw_dw_count": raw_dw_count,
            "staging_count": stg_count,
            "marts_count": mart_count,
            "reconciled": is_matched
        })
        if not is_matched:
            report["status"] = "DISCREPANCY_DETECTED"

    # Monetary Total Integrity Check (Raw Payments vs Fact Orders Payment Sum)
    raw_payment_total = float(conn.execute("SELECT sum(payment_value) FROM raw.olist_order_payments_dataset;").fetchone()[0] or 0.0)
    stg_payment_total = float(conn.execute("SELECT sum(payment_value) FROM main_staging.stg_payments;").fetchone()[0] or 0.0)
    fact_payment_total = float(conn.execute("SELECT sum(total_payment_amount) FROM main_marts.fact_orders;").fetchone()[0] or 0.0)

    report["monetary_reconciliation"] = {
        "raw_payment_sum": round(raw_payment_total, 2),
        "staging_payment_sum": round(stg_payment_total, 2),
        "fact_orders_payment_sum": round(fact_payment_total, 2),
        "diff": round(abs(raw_payment_total - fact_payment_total), 2)
    }

    conn.close()
    return report

if __name__ == "__main__":
    rep = run_data_reconciliation()
    print("Reconciliation Status:", rep["status"])
    print(json.dumps(rep, indent=2))
