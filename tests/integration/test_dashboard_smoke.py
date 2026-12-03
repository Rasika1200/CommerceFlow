"""
Smoke test: every Streamlit page renders without errors for every store whose
warehouse has been built (Olist always in CI; Online Retail II when built).
"""

import glob
import os

import pytest
from streamlit.testing.v1 import AppTest

from commerceflow.config import load_config

PAGES = [os.path.abspath(p) for p in ["dashboard/app.py"] + sorted(glob.glob("dashboard/pages/*.py"))]
STORES = [c for c in sorted(glob.glob("configs/*.yml")) if os.path.exists(load_config(c).duckdb_path)]


@pytest.mark.skipif(not STORES, reason="no warehouse built")
@pytest.mark.parametrize("store", STORES)
@pytest.mark.parametrize("page", PAGES, ids=os.path.basename)
def test_page_renders_without_errors(page, store, monkeypatch):
    monkeypatch.setenv("COMMERCEFLOW_CONFIG", store)
    monkeypatch.setenv("DUCKDB_PATH", load_config(store).duckdb_path)
    at = AppTest.from_file(page, default_timeout=90).run()
    assert not at.exception, [e.value for e in at.exception]
    assert not at.error, [e.value for e in at.error]
