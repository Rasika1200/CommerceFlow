"""
Database helpers for the Streamlit dashboard: read the active store's dbt marts.
"""

import json
import os

import duckdb
import pandas as pd
import streamlit as st

from commerceflow.config import load_config, warehouse_path


@st.cache_data(ttl=60)
def _query(query: str, path: str) -> pd.DataFrame:
    conn = duckdb.connect(path, read_only=True)
    try:
        return conn.execute(query).fetchdf()
    except Exception as e:  # noqa: BLE001 - show any query problem in the UI
        st.error(f"Database Query Error: {e}")
        return pd.DataFrame()
    finally:
        conn.close()


def run_query(query: str) -> pd.DataFrame:
    """Run SQL against the active store's DuckDB warehouse."""
    path = warehouse_path()
    if not os.path.exists(path):
        st.error(f"Database not found at '{path}'. Run `python -m commerceflow run` first.")
        return pd.DataFrame()
    return _query(query, path)


def store():
    return load_config()


def quality_report() -> dict | None:
    path = load_config().quality_report_path
    if os.path.exists(path):
        with open(path) as f:
            return json.load(f)
    return None


def capability(name: str) -> bool:
    report = quality_report()
    return bool(report and report["capabilities"].get(name, {}).get("enabled"))


def get_pipeline_metrics_history() -> list:
    """Reads execution history metrics JSON."""
    metrics_path = os.path.join(load_config().artifacts_dir, "metrics_history.json")
    if os.path.exists(metrics_path):
        with open(metrics_path) as f:
            return json.load(f)
    return []
