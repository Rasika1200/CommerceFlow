"""
Page 5: Data Pipeline Monitoring & Observability Dashboard
"""

import os
import sys

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "../.."))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

import glob

import pandas as pd
import streamlit as st

try:
    from dashboard.components.db import get_pipeline_metrics_history, run_query
except ImportError:
    from components.db import get_pipeline_metrics_history, run_query

st.set_page_config(page_title="Pipeline Monitoring | CommerceFlow", layout="wide")

st.title("⚡ Pipeline Health & Observability")
st.markdown("Real-time telemetry, execution runtime metrics, data freshness SLAs, quality test gates, and quarantine inspector.")

# 1. Latest Execution Status Overview
history = get_pipeline_metrics_history()

if history:
    latest = history[-1]
    status = latest.get("status", "UNKNOWN")
    run_id = latest.get("run_id", "N/A")
    completed_at = latest.get("completed_at", "N/A")
    duration = latest.get("total_duration_sec", 0.0)
    records = latest.get("records_processed", 0)
    dq_passed = latest.get("data_quality_passed", False)

    c1, c2, c3, c4, c5 = st.columns(5)
    
    status_color = "🟢" if status == "SUCCESS" else "🔴"
    c1.metric("Pipeline Status", f"{status_color} {status}")
    c2.metric("Run ID", run_id[:16])
    c3.metric("Last Completed", completed_at[:19].replace("T", " "))
    c4.metric("Total Duration", f"{duration:.2f}s")
    c5.metric("Quality Gate", "✅ PASSED" if dq_passed else "❌ FAILED")

else:
    st.warning("No pipeline execution history recorded yet. Run `python orchestration/runner.py` to trigger a run.")

st.markdown("---")

# 2. Pipeline Execution Telemetry & Historical Trends
st.subheader("📜 Execution History Log")
if history:
    df_hist = pd.DataFrame(history)
    st.dataframe(df_hist, width='stretch')

# 3. Data Freshness & Table Record Counts in Warehouse
st.subheader("📊 Data Warehouse Freshness & Table Metrics")
freshness_sql = """
SELECT
    'fact_orders' as table_name,
    count(*) as record_count,
    max(_ingested_at) as last_ingested_at
FROM main_marts.fact_orders
UNION ALL
SELECT
    'fact_order_items' as table_name,
    count(*) as record_count,
    max(_ingested_at) as last_ingested_at
FROM main_marts.fact_order_items
UNION ALL
SELECT
    'dim_customers' as table_name,
    count(*) as record_count,
    max(_ingested_at) as last_ingested_at
FROM main_marts.dim_customers
UNION ALL
SELECT
    'dim_products' as table_name,
    count(*) as record_count,
    max(_ingested_at) as last_ingested_at
FROM main_marts.dim_products;
"""
df_fresh = run_query(freshness_sql)
st.dataframe(df_fresh, width='stretch')

# 4. Quarantine Inspector
st.markdown("---")
st.subheader("🛡️ Data Quarantine Inspector")
st.markdown("Inspect bad/corrupted records rejected during raw ingestion schema checks.")

from commerceflow.config import load_config  # noqa: E402

quarantine_files = sorted(glob.glob(os.path.join(load_config().artifacts_dir, "quarantine", "*.csv")), reverse=True)
if quarantine_files:
    selected_file = st.selectbox("Select Quarantined File to Inspect", quarantine_files)
    if selected_file:
        df_q = pd.read_csv(selected_file)
        st.warning(f"{len(df_q):,} records were quarantined in this file (kept out of the warehouse)")
        st.dataframe(df_q, width='stretch')
else:
    st.success("🎉 Quarantine Clean: 0 records rejected in current environment!")
