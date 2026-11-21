"""
Smoke test: every Streamlit page renders against the built warehouse without errors.
"""

import glob
import os

import pytest
from streamlit.testing.v1 import AppTest

PAGES = [os.path.abspath(p) for p in ["dashboard/app.py"] + sorted(glob.glob("dashboard/pages/*.py"))]


@pytest.mark.skipif(not os.path.exists("./data/commerceflow.duckdb"), reason="warehouse not built")
@pytest.mark.parametrize("page", PAGES)
def test_page_renders_without_errors(page):
    at = AppTest.from_file(page, default_timeout=60).run()
    assert not at.exception, [e.value for e in at.exception]
    assert not at.error, [e.value for e in at.error]
