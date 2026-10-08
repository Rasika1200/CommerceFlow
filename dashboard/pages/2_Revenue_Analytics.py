"""
Page 2: Revenue Analytics Dashboard
"""

import sys
import os
ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "../.."))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

import streamlit as st
import plotly.express as px

try:
    from dashboard.components.db import run_query
except ImportError:
    from components.db import run_query

st.set_page_config(page_title="Revenue Analytics | CommerceFlow", layout="wide")

st.title("💰 Revenue Analytics")
st.markdown("In-depth analysis of revenue trends, regional performance, payment methods, and freight costs.")

# 1. State-wise Geographic Revenue
st.subheader("🗺️ Revenue by Geographic Region (State)")
geo_sql = """
SELECT
    primary_state as customer_state,
    aggregate_revenue as total_revenue,
    aggregate_orders as total_orders
FROM main_marts.agg_customer_metrics
ORDER BY total_revenue DESC;
"""
df_geo = run_query(geo_sql)

if not df_geo.empty:
    col1, col2 = st.columns([3, 2])
    with col1:
        fig_geo = px.bar(
            df_geo,
            x="customer_state",
            y="total_revenue",
            color="total_revenue",
            labels={"customer_state": "State", "total_revenue": "Revenue ($)"},
            title="Total Revenue by Customer State",
            color_continuous_scale="Tealgrn"
        )
        fig_geo.update_layout(template="plotly_dark", paper_bgcolor="rgba(0,0,0,0)")
        st.plotly_chart(fig_geo, use_container_width=True)

    with col2:
        st.dataframe(df_geo, use_container_width=True)

st.markdown("---")

# 2. Payment Method Distribution & Freight vs Item Cost
col3, col4 = st.columns(2)

with col3:
    st.subheader("💳 Payment Method Distribution")
    pay_sql = """
    SELECT
        payment_type,
        sum(payment_value) as total_payment_value,
        count(payment_key) as total_transactions
    FROM main_marts.fact_payments
    GROUP BY payment_type;
    """
    df_pay = run_query(pay_sql)
    if not df_pay.empty:
        fig_pay = px.pie(
            df_pay,
            names="payment_type",
            values="total_payment_value",
            title="Revenue Share by Payment Type",
            hole=0.4,
            color_discrete_sequence=px.colors.sequential.RdBu
        )
        fig_pay.update_layout(template="plotly_dark", paper_bgcolor="rgba(0,0,0,0)")
        st.plotly_chart(fig_pay, use_container_width=True)

with col4:
    st.subheader("📦 Product Cost vs Freight Revenue")
    split_sql = """
    SELECT
        sum(gross_product_revenue) as product_revenue,
        sum(gross_freight_revenue) as freight_revenue
    FROM main_marts.agg_daily_revenue;
    """
    df_split = run_query(split_sql)
    if not df_split.empty:
        p_rev = df_split["product_revenue"].iloc[0] or 0.0
        f_rev = df_split["freight_revenue"].iloc[0] or 0.0
        fig_split = px.bar(
            x=["Product Price", "Freight Fee"],
            y=[p_rev, f_rev],
            color=["Product Price", "Freight Fee"],
            title="Product Revenue vs Freight Fee Revenue",
            labels={"x": "Revenue Component", "y": "Amount ($)"},
            color_discrete_sequence=["#818cf8", "#34d399"]
        )
        fig_split.update_layout(template="plotly_dark", paper_bgcolor="rgba(0,0,0,0)")
        st.plotly_chart(fig_split, use_container_width=True)
