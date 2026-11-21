"""
CommerceFlow analytics dashboard (Streamlit).
Home page: headline KPIs from the dbt marts. Detailed pages live in dashboard/pages/.
Run: streamlit run dashboard/app.py
"""

import os
import sys

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

import plotly.express as px
import streamlit as st

from dashboard.components.db import run_query

st.set_page_config(page_title="CommerceFlow | Olist E-commerce Analytics", layout="wide")

st.title("CommerceFlow: Olist E-commerce Analytics")
st.caption(
    "Real Brazilian marketplace data (Olist, ~100k orders, Sep 2016 to Oct 2018) ingested, "
    "validated and modeled with dbt into a DuckDB star schema. Use the sidebar for detailed pages."
)

kpi = run_query("""
    SELECT
        count(*) AS orders,
        count(*) FILTER (WHERE order_status = 'delivered') AS delivered,
        sum(total_payment_amount) FILTER (WHERE order_status = 'delivered') AS revenue,
        avg(total_payment_amount) FILTER (WHERE order_status = 'delivered') AS aov,
        avg(is_on_time_delivery::INT) FILTER (
            WHERE order_status = 'delivered' AND order_delivered_customer_at IS NOT NULL
        ) AS on_time_rate
    FROM main_marts.fact_orders
""")
cust = run_query("""
    SELECT count(*) AS customers,
           avg((total_orders_placed > 1)::INT) AS repeat_rate
    FROM main_marts.dim_customers
""")

if not kpi.empty and not cust.empty:
    k, c = kpi.iloc[0], cust.iloc[0]
    cols = st.columns(5)
    cols[0].metric("Orders", f"{int(k.orders):,}")
    cols[1].metric("Delivered revenue (BRL)", f"R$ {k.revenue / 1e6:,.2f}M")
    cols[2].metric("Avg order value", f"R$ {k.aov:,.2f}")
    cols[3].metric("On-time delivery", f"{k.on_time_rate:.1%}")
    cols[4].metric("Repeat customers", f"{c.repeat_rate:.1%}", help=f"of {int(c.customers):,} unique customers")

    st.markdown("### Late deliveries drive bad reviews")
    rev = run_query("""
        SELECT CASE WHEN is_on_time_delivery THEN 'On time' ELSE 'Late' END AS delivery,
               round(avg(avg_review_score), 2) AS avg_review_score,
               count(*) AS orders
        FROM main_marts.fact_orders
        WHERE order_status = 'delivered'
          AND order_delivered_customer_at IS NOT NULL
          AND avg_review_score IS NOT NULL
        GROUP BY 1 ORDER BY 1 DESC
    """)
    left, right = st.columns([2, 3])
    with left:
        fig = px.bar(rev, x="delivery", y="avg_review_score", text="avg_review_score",
                     range_y=[0, 5], labels={"delivery": "", "avg_review_score": "Avg review (1-5)"})
        fig.update_traces(marker_color=["#2563eb", "#dc2626"][: len(rev)])
        st.plotly_chart(fig, width='stretch')
    with right:
        trend = run_query("""
            SELECT d.year_month, sum(r.total_orders) AS orders
            FROM main_marts.agg_daily_revenue r
            JOIN main_marts.dim_date d ON r.order_date_key = d.date_key
            GROUP BY 1 ORDER BY 1
        """)
        st.plotly_chart(px.line(trend, x="year_month", y="orders", title="Monthly orders"),
                        width='stretch')
else:
    st.info("Warehouse not found. Run `python scripts/download_olist.py` then "
            "`python orchestration/runner.py`.")
