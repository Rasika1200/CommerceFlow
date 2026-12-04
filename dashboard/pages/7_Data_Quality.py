"""
Data quality and capabilities for the active store: what the adapter mapped, what was
quarantined and why, and which CommerceFlow features this store's data supports.
"""

import os
import sys

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

import pandas as pd
import streamlit as st

from dashboard.components.db import quality_report, store

cfg = store()
st.set_page_config(page_title="Data Quality | CommerceFlow", layout="wide")
st.title("Data quality and capabilities")
report = quality_report()
if not report:
    st.info("No report yet. It is written on every ingestion run.")
    st.stop()

st.caption(f"{report['store']}, adapter `{report['adapter']}`, generated {report['generated_at']}")

st.subheader("What this store's data supports")
caps = pd.DataFrame([{"Feature": c["what"], "Status": "on" if c["enabled"] else "off", "Detail": c["detail"]}
                     for c in report["capabilities"].values()])
st.dataframe(caps, width="stretch", hide_index=True)

st.subheader("Tables")
tables = pd.DataFrame([{
    "Table": name, "Source": t["source"], "Rows loaded": t["rows_loaded"], "Quarantined": t["rows_quarantined"],
    "Columns not provided": ", ".join(t["columns_defaulted"]) or "-",
} for name, t in report["tables"].items()])
st.dataframe(tables, width="stretch", hide_index=True)

st.subheader("Issues found")
issues = []
for name, t in report["tables"].items():
    issues += [{"Table": name, "Issue": f"`{col}` not readable as its contract type (set to NULL)", "Rows": n}
               for col, n in t["cast_failures"].items()]
    issues += [{"Table": name, "Issue": f"Quarantined: {reason}", "Rows": n}
               for reason, n in t["quarantine_reasons"].items()]
if issues:
    st.dataframe(pd.DataFrame(issues), width="stretch", hide_index=True)
else:
    st.success("None: every value converted to its contract type and passed validation.")
