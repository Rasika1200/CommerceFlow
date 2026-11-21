"""
Warehouse reconciliation tests: row counts and payment totals must match
from raw CSV -> DuckDB raw -> staging -> marts. Runs after the pipeline.
"""

import os

import pytest

from tests.data_quality.reconciliation import run_data_reconciliation

pytestmark = pytest.mark.skipif(
    not os.path.exists("./data/commerceflow.duckdb"),
    reason="warehouse not built; run orchestration/runner.py first",
)


def test_row_counts_reconcile_across_layers():
    report = run_data_reconciliation()
    bad = [r for r in report["reconciliation"] if not r["reconciled"]]
    assert not bad, f"Layer row counts disagree: {bad}"


def test_payment_totals_reconcile_to_the_cent():
    report = run_data_reconciliation()
    assert report["monetary_reconciliation"]["diff"] <= 0.01
