"""
Database Connection and Query Helper for Streamlit Dashboard.
Connects directly to the transformed analytical warehouse models in DuckDB.
"""

import os

import duckdb
import pandas as pd
import streamlit as st

DUCKDB_PATH = os.getenv("DUCKDB_PATH", "./data/commerceflow.duckdb")

@st.cache_data(ttl=60)
def run_query(query: str) -> pd.DataFrame:
    """Executes SQL query against DuckDB and returns Pandas DataFrame."""
    if not os.path.exists(DUCKDB_PATH):
        st.error(f"Database not found at '{DUCKDB_PATH}'. Please run the pipeline first.")
        return pd.DataFrame()
    
    conn = duckdb.connect(DUCKDB_PATH, read_only=True)
    try:
        df = conn.execute(query).fetchdf()
        return df
    except Exception as e:
        st.error(f"Database Query Error: {e}")
        return pd.DataFrame()
    finally:
        conn.close()

def get_pipeline_metrics_history() -> list:
    """Reads execution history metrics JSON."""
    metrics_path = "./data/processed/metrics_history.json"
    if os.path.exists(metrics_path):
        import json
        with open(metrics_path, "r") as f:
            return json.load(f)
    return []
