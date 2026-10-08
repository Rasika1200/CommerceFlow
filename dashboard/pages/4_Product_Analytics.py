"""
Page 4: Product Analytics Dashboard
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

st.set_page_config(page_title="Product Analytics | CommerceFlow", layout="wide")

st.title("📦 Product & Seller Analytics")
st.markdown("Detailed breakdown of top-selling SKUs, category sales, review ratings, and seller delivery speed.")

# 1. Top 10 Products by Revenue
st.subheader("🔥 Top 10 Products by Sales Revenue")
top_prod_sql = """
SELECT
    product_id,
    category_name_en,
    total_units_sold,
    total_revenue_generated
FROM main_marts.dim_products
ORDER BY total_revenue_generated DESC
LIMIT 10;
"""
df_top = run_query(top_prod_sql)

if not df_top.empty:
    col1, col2 = st.columns([2, 1])
    with col1:
        fig_top = px.bar(
            df_top,
            x="total_revenue_generated",
            y="product_id",
            orientation="h",
            color="category_name_en",
            title="Top 10 Products (Revenue $)",
            labels={"total_revenue_generated": "Revenue ($)", "product_id": "Product ID"}
        )
        fig_top.update_layout(
            template="plotly_dark",
            paper_bgcolor="rgba(0,0,0,0)",
            yaxis=dict(autorange="reversed")
        )
        st.plotly_chart(fig_top, use_container_width=True)

    with col2:
        st.dataframe(df_top[["product_id", "category_name_en", "total_revenue_generated"]], use_container_width=True)

st.markdown("---")

# 2. Review Ratings & Satisfaction Analysis
col3, col4 = st.columns(2)

with col3:
    st.subheader("⭐ Review Score Distribution")
    rev_sql = """
    SELECT
        review_score,
        count(review_id) as review_count
    FROM main_marts.fact_reviews
    GROUP BY review_score
    ORDER BY review_score DESC;
    """
    df_rev = run_query(rev_sql)
    if not df_rev.empty:
        fig_rev = px.bar(
            df_rev,
            x="review_score",
            y="review_count",
            color="review_score",
            title="Distribution of Customer Review Ratings (1 to 5 Stars)",
            labels={"review_score": "Review Score", "review_count": "Count"},
            color_continuous_scale="Viridis"
        )
        fig_rev.update_layout(template="plotly_dark", paper_bgcolor="rgba(0,0,0,0)")
        st.plotly_chart(fig_rev, use_container_width=True)

with col4:
    st.subheader("🚚 Delivery Speed vs Rating")
    del_sql = """
    SELECT
        avg_review_score,
        delivery_duration_days
    FROM main_marts.fact_orders
    WHERE order_status = 'delivered' AND avg_review_score IS NOT NULL AND delivery_duration_days IS NOT NULL
    LIMIT 500;
    """
    df_del = run_query(del_sql)
    if not df_del.empty:
        fig_del = px.scatter(
            df_del,
            x="delivery_duration_days",
            y="avg_review_score",
            title="Impact of Delivery Duration on Review Score",
            labels={"delivery_duration_days": "Delivery Time (Days)", "avg_review_score": "Review Score"},
            opacity=0.6,
            color_discrete_sequence=["#f43f5e"]
        )
        fig_del.update_layout(template="plotly_dark", paper_bgcolor="rgba(0,0,0,0)")
        st.plotly_chart(fig_del, use_container_width=True)
