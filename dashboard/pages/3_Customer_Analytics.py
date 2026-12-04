"""
Page 3: Customer Analytics Dashboard
"""

import os
import sys

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "../.."))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

import plotly.express as px
import streamlit as st

try:
    from dashboard.components.db import run_query
except ImportError:
    from components.db import run_query

st.set_page_config(page_title="Customer Analytics | CommerceFlow", layout="wide")

st.title("👥 Customer Analytics & Cohorts")
st.markdown("Insights on repeat purchase behavior, customer lifetime value (LTV), purchase frequency, and state-wise cohorts.")

# 1. New vs Returning Customer Overview
st.subheader("🔁 Repeat Purchase Performance")

repeat_sql = """
SELECT
    count(distinct customer_unique_id) as total_customers,
    count(case when total_delivered_orders > 1 then customer_unique_id end) as repeat_customers,
    avg(total_lifetime_spend) as overall_avg_ltv
FROM main_marts.dim_customers
WHERE total_delivered_orders > 0;   -- customers with at least one completed order
"""
df_rep = run_query(repeat_sql)

if not df_rep.empty:
    total_cust = df_rep["total_customers"].iloc[0] or 0
    repeat_cust = df_rep["repeat_customers"].iloc[0] or 0
    single_cust = total_cust - repeat_cust
    repeat_rate = round((repeat_cust / total_cust * 100), 2) if total_cust > 0 else 0.0
    avg_ltv = df_rep["overall_avg_ltv"].iloc[0] or 0.0

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Total Unique Customers", f"{total_cust:,}")
    col2.metric("Repeat Customers", f"{repeat_cust:,}")
    col3.metric("Repeat Purchase Rate", f"{repeat_rate:.2f}%")
    col4.metric("Avg Customer Lifetime Value", f"${avg_ltv:,.2f}")

    col5, col6 = st.columns(2)
    with col5:
        fig_pie = px.pie(
            names=["One-time Buyers", "Repeat Buyers"],
            values=[single_cust, repeat_cust],
            title="Customer Retention Ratio",
            hole=0.4,
            color_discrete_sequence=["#64748b", "#38bdf8"]
        )
        fig_pie.update_layout(template="plotly_dark", paper_bgcolor="rgba(0,0,0,0)")
        st.plotly_chart(fig_pie, width='stretch')

    with col6:
        # Purchase frequency distribution
        freq_sql = """
        SELECT
            total_orders_placed as orders_count,
            count(customer_unique_id) as customer_count
        FROM main_marts.dim_customers
        GROUP BY total_orders_placed
        ORDER BY total_orders_placed;
        """
        df_freq = run_query(freq_sql)
        if not df_freq.empty:
            fig_freq = px.bar(
                df_freq,
                x="orders_count",
                y="customer_count",
                title="Customer Order Frequency Distribution",
                labels={"orders_count": "Orders Placed", "customer_count": "Number of Customers"},
                color_discrete_sequence=["#c084fc"]
            )
            fig_freq.update_layout(template="plotly_dark", paper_bgcolor="rgba(0,0,0,0)")
            st.plotly_chart(fig_freq, width='stretch')

# 2. State-wise Customer Cohort Table
st.subheader("📍 Regional Customer Cohort Summary")
cohort_sql = """
SELECT
    customer_state,
    total_unique_customers,
    aggregate_orders,
    aggregate_revenue,
    avg_customer_lifetime_value,
    repeat_customers,
    repeat_purchase_rate_pct
FROM main_marts.agg_customer_metrics
ORDER BY aggregate_revenue DESC;
"""
df_cohort = run_query(cohort_sql)
st.dataframe(df_cohort, width='stretch')
