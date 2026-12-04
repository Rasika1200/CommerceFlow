"""
Generalization checks on a second, differently shaped real dataset (Online Retail II):
the same contract, models and tests run unchanged, and features the data cannot
support are switched off with a stated reason instead of failing or inventing numbers.
"""

import json
import os

import duckdb
import pytest

from commerceflow.config import load_config
from tests.data_quality.reconciliation import run_data_reconciliation

CFG = load_config("configs/online_retail_ii.yml")
pytestmark = pytest.mark.skipif(not os.path.exists(CFG.duckdb_path), reason="Online Retail II store not built")


def test_layers_reconcile():
    report = run_data_reconciliation(CFG.duckdb_path)
    assert report["status"] == "PASSED", report


def test_capabilities_reflect_the_data():
    with open(CFG.quality_report_path) as f:
        caps = json.load(f)["capabilities"]
    assert caps["core_sales_analytics"]["enabled"]
    assert not caps["delivery_performance"]["enabled"] and not caps["review_analytics"]["enabled"]


def test_late_model_refuses_without_delivery_dates():
    with open(f"{CFG.late_model_dir}/metadata.json") as f:
        meta = json.load(f)
    assert meta["status"] == "skipped" and "promised delivery date" in meta["reason"]
    assert not os.path.exists(f"{CFG.late_model_dir}/model.json")


def test_cancellations_quarantined_not_counted_as_revenue():
    with open(CFG.quality_report_path) as f:
        items = json.load(f)["tables"]["order_items"]
    assert items["quarantine_reasons"].get("Non-positive value in 'quantity'", 0) > 0
    with duckdb.connect(CFG.duckdb_path, read_only=True) as c:
        canceled_revenue = c.execute("SELECT coalesce(sum(total_payment_amount), 0) FROM main_marts.fact_orders "
                                     "WHERE order_status = 'canceled'").fetchone()[0]
    assert canceled_revenue == 0
