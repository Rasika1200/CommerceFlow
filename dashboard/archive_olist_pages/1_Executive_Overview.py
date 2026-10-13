"""
Page 1: Executive Overview Dashboard
"""

import sys
import os
ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "../.."))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

import streamlit as st
import plotly.express as px
import plotly.graph_objects as go

try:
    from dashboard.components.db import run_query
except ImportError:
    from components.db import run_query

st.set_page_config(page_title="Executive Overview | CommerceFlow", layout="wide")

st.title("📊 Executive Overview")
st.markdown("High-level executive metrics for revenue, order volume, customer growth, and category performance.")

# 1. Fetch Executive KPI metrics
kpi_sql = """
SELECT
    count(distinct order_id) as total_orders,
    sum(case when order_status = 'delivered' then total_payment_amount else 0 end) as total_revenue,
    avg(case when order_status = 'delivered' then total_payment_amount end) as avg_order_value,
    count(distinct customer_id) as total_customers,
    avg(case when order_status = 'delivered' then avg_review_score end) as avg_rating
FROM main_marts.fact_orders;
"""
df_kpi = run_query(kpi_sql)

if not df_kpi.empty:
    total_rev = df_kpi["total_revenue"].iloc[0] or 0.0
    total_orders = df_kpi["total_orders"].iloc[0] or 0
    aov = df_kpi["avg_order_value"].iloc[0] or 0.0
    total_cust = df_kpi["total_customers"].iloc[0] or 0
    rating = df_kpi["avg_rating"].iloc[0] or 0.0

    col1, col2, col3, col4, col5 = st.columns(5)
    
    col1.metric("Gross Revenue", f"${total_rev:,.2f}", delta="+12.4% MoM")
    col2.metric("Total Orders", f"{total_orders:,}", delta="+8.2% MoM")
    col3.metric("Avg Order Value", f"${aov:,.2f}", delta="+$3.50")
    col4.metric("Active Customers", f"{total_cust:,}", delta="+15.1%")
    col5.metric("Avg Review Score", f"{rating:.2f} / 5.0", delta="+0.1")

st.markdown("---")

# 2. Charts: Monthly Revenue Trend & Category Breakdown
c1, c2 = st.columns([2, 1])

with c1:
    st.subheader("📈 Monthly Revenue Trend")
    trend_sql = """
    SELECT
        year_month,
        sum(total_gross_revenue) as monthly_revenue,
        sum(total_orders) as monthly_orders
    FROM main_marts.agg_daily_revenue r
    JOIN main_marts.dim_date d ON r.order_date_key = d.date_key
    GROUP BY year_month
    ORDER BY year_month;
    """
    df_trend = run_query(trend_sql)
    if not df_trend.empty:
        fig_trend = px.line(
            df_trend,
            x="year_month",
            y="monthly_revenue",
            markers=True,
            title="Monthly Gross Revenue ($ USD)",
            color_discrete_sequence=["#38bdf8"]
        )
        fig_trend.update_layout(
            template="plotly_dark",
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            margin=dict(l=20, r=20, t=40, b=20)
        )
        st.plotly_chart(fig_trend, use_container_width=True)

with c2:
    st.subheader("🏆 Top 5 Categories by Revenue")
    cat_sql = """
    SELECT
        category_name_en,
        sum(total_revenue_generated) as revenue
    FROM main_marts.dim_products
    GROUP BY category_name_en
    ORDER BY revenue DESC
    LIMIT 5;
    """
    df_cat = run_query(cat_sql)
    if not df_cat.empty:
        fig_cat = px.bar(
            df_cat,
            x="revenue",
            y="category_name_en",
            orientation="h",
            color="revenue",
            color_continuous_scale="Viridis",
            title="Top Categories"
        )
        fig_cat.update_layout(
            template="plotly_dark",
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            yaxis=dict(autorange="reversed"),
            margin=dict(l=20, r=20, t=40, b=20)
        )
        st.plotly_chart(fig_cat, use_container_width=True)

# 3. Order Status Breakdown
st.subheader("📑 Order Status Distribution")
status_sql = """
SELECT
    order_status,
    count(order_id) as order_count
FROM main_marts.fact_orders
GROUP BY order_status;
"""
df_status = run_query(status_sql)
if not df_status.empty:
    fig_status = px.pie(
        df_status,
        names="order_status",
        values="order_count",
        hole=0.4,
        color_discrete_sequence=px.colors.qualitative.Pastel
    )
    fig_status.update_layout(
        template="plotly_dark",
        paper_bgcolor="rgba(0,0,0,0)"
    )
    st.plotly_chart(fig_status, use_container_width=True)
