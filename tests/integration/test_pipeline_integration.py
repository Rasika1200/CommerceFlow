"""
End-to-End Integration Tests for CommerceFlow Data Platform.
Verifies raw ingestion, warehouse loading, dbt transformations, and marts table validity.
"""

import os
import pytest
import duckdb
from orchestration.runner import PipelineOrchestrator

def test_full_pipeline_execution():
    orchestrator = PipelineOrchestrator()
    metrics = orchestrator.run_pipeline(is_incremental=False)

    assert metrics["status"] == "SUCCESS"
    assert metrics["data_quality_passed"] is True
    assert metrics["records_processed"] > 0

    # Query DuckDB warehouse to verify marts models
    conn = duckdb.connect("./data/commerceflow.duckdb", read_only=True)
    
    # 1. Fact orders table check
    fact_orders_count = conn.execute("SELECT count(*) FROM main_marts.fact_orders;").fetchone()[0]
    assert fact_orders_count > 0

    # 2. Dim customers table check
    dim_customers_count = conn.execute("SELECT count(*) FROM main_marts.dim_customers;").fetchone()[0]
    assert dim_customers_count > 0

    # 3. Revenue aggregate check
    agg_rev_count = conn.execute("SELECT count(*) FROM main_marts.agg_daily_revenue;").fetchone()[0]
    assert agg_rev_count > 0

    conn.close()
