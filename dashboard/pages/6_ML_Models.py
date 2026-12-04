"""
ML models: late-delivery risk (XGBoost, time-based evaluation) and customer value
(RFM + K-Means segments, BG/NBD + Gamma-Gamma CLV).
"""

import json
import os
import sys

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

import pandas as pd
import plotly.express as px
import streamlit as st

from dashboard.components.db import run_query, store

st.set_page_config(page_title="ML Models | CommerceFlow", layout="wide")
st.title("ML models")

cfg = store()
LATE_META = os.path.join(cfg.late_model_dir, "metadata.json")
CV_SUMMARY = os.path.join(cfg.customer_value_dir, "summary.json")
st.caption(f"Store: {cfg.name}")

# ---------------------------------------------------------------- late delivery
st.header("Late-delivery risk")
if not os.path.exists(LATE_META):
    st.info("Model not trained yet. Run `PYTHONPATH=. python ml/train_late_delivery.py`.")
else:
    with open(LATE_META) as f:
        meta = json.load(f)
if os.path.exists(LATE_META) and meta.get("status") == "skipped":
    st.warning(f"Not trained for this store: {meta['reason']}.")
elif os.path.exists(LATE_META):
    name = meta["model_name"]
    st.caption(
        f"Selected by rolling-origin cross-validation: **{name}**. Scored once on orders "
        f"placed from {meta['test_start']} onward. Features use only information known when the order is approved."
    )
    test = pd.DataFrame(meta["test"]).T
    m = test.loc[name]
    c = st.columns(4)
    c[0].metric("Test ROC-AUC", f"{m.roc_auc:.3f}")
    c[1].metric("Test PR-AUC", f"{m.pr_auc:.3f}", help=f"base rate {m.base_rate:.1%}")
    c[2].metric("Late orders caught in top 10%", f"{m.recall_top10pct:.0%}")
    c[3].metric("Lift in top 10%", f"{m.lift_top10pct:.1f}x")

    left, right = st.columns(2)
    with left:
        st.subheader("Hold-out comparison")
        st.dataframe(test[["roc_auc", "pr_auc", "precision_top10pct", "recall_top10pct", "lift_top10pct"]],
                     width="stretch")
        st.subheader("Cross-validation (model selection)")
        cv = pd.DataFrame(meta["cv"]).T.sort_values("roc_auc", ascending=False)
        st.dataframe(cv, width="stretch")
    with right:
        shap_png = os.path.join(cfg.late_model_dir, "shap_summary.png")
        if os.path.exists(shap_png):
            st.subheader("What drives the risk (SHAP)")
            st.image(shap_png)

# ---------------------------------------------------------------- customer value
st.header("Customer segments and lifetime value")
cv_status = {}
if os.path.exists(CV_SUMMARY):
    with open(CV_SUMMARY) as f:
        cv_status = json.load(f)
if cv_status.get("status") == "skipped":
    st.warning(f"Customer segmentation not run for this store: {cv_status['reason']}.")
    st.stop()
seg = run_query("""
    SELECT segment, count(*) AS customers, round(avg(monetary), 2) AS avg_spend,
           round(avg(pred_purchases_365d), 4) AS expected_purchases_12m, round(sum(clv_12m), 0) AS clv_12m_total,
           round(avg(clv_12m), 2) AS avg_clv_12m
    FROM ml_outputs.customer_segments GROUP BY 1 ORDER BY clv_12m_total DESC
""")
if seg.empty:
    st.info("Segments not scored yet. Run `PYTHONPATH=. python ml/customer_value.py`.")
else:
    left, right = st.columns([3, 2])
    with left:
        st.dataframe(seg, width="stretch")
    with right:
        st.plotly_chart(px.pie(seg, names="segment", values="customers", title="Customers by segment", hole=0.5),
                        width="stretch")
    if os.path.exists(CV_SUMMARY):
        with open(CV_SUMMARY) as f:
            val = json.load(f).get("bgnbd_validation", {})
    else:
        val = {}
    if val.get("status") == "skipped":
        st.warning(f"Lifetime value not modeled for this store: {val['reason']}. Segments are still shown.")
    elif val:
        st.caption(
            f"BG/NBD validated out of time: fit on orders to {val['calibration_end']}, it predicted "
            f"{val['predicted_holdout_repeat_purchases']:.0f} repeat purchases over the next {val['holdout_days']} days "
            f"vs {val['actual_holdout_repeat_purchases']} actual. Customers in its top decile returned at "
            f"{val['holdout_return_rate_top_decile']:.1%} vs {val['holdout_return_rate_other_90pct']:.1%} for the rest."
        )
