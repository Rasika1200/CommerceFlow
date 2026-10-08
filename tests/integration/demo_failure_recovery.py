"""
Controlled Pipeline Failure & Recovery Demonstration Script.
Demonstrates injecting invalid data, triggering validation failure,
isolating corrupt records into quarantine, and maintaining warehouse integrity.
"""

import os
import pandas as pd
from ingestion.validate import DataValidator

def run_failure_demo():
    print("=" * 60)
    print("🚨 DEMONSTRATION: CONTROLLED PIPELINE FAILURE & RECOVERY")
    print("=" * 60)

    validator = DataValidator(quarantine_dir="./data/quarantine")

    # Construct invalid dataset with schema and timestamp violations
    corrupt_df = pd.DataFrame([
        {"order_id": None, "customer_id": "cust_100", "order_status": "delivered", "order_purchase_timestamp": "2025-01-01 10:00:00"}, # Null PK
        {"order_id": "ord_invalid_ts", "customer_id": "cust_101", "order_status": "delivered", "order_purchase_timestamp": "2025-06-01 10:00:00", "order_delivered_customer_date": "2025-01-01 10:00:00"}, # Delivery date before purchase date
        {"order_id": "ord_valid_001", "customer_id": "cust_102", "order_status": "delivered", "order_purchase_timestamp": "2025-01-01 10:00:00", "order_delivered_customer_date": "2025-01-05 10:00:00"} # Valid record
    ])

    print("\n1. Ingesting raw stream with 3 records (2 corrupt, 1 valid)...")
    valid_df, quarantined_df, metrics = validator.validate(corrupt_df, "olist_orders_dataset")

    print("\n2. Validation Outcome:")
    print(f" -> Total Records Processed: {metrics['records_read']}")
    print(f" -> Valid Records Passed to Warehouse: {metrics['records_written']}")
    print(f" -> Corrupted Records Isolated to Quarantine: {metrics['records_rejected']}")

    print("\n3. Inspecting Quarantined Violations:")
    for idx, row in quarantined_df.iterrows():
        print(f" -> Isolated Row [Order ID: {row['order_id']}]: Reason = '{row.get('quarantine_reason')}'")

    assert len(quarantined_df) == 2
    assert len(valid_df) == 1
    print("\n" + "=" * 60)
    print("✅ FAILURE DEMONSTRATION PASSED: Warehouse protected from contamination!")
    print("=" * 60)

if __name__ == "__main__":
    run_failure_demo()
