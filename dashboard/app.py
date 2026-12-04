"""
CommerceFlow analytics dashboard (Streamlit) for the active store.
Home page: headline KPIs from the dbt marts. Detailed pages live in dashboard/pages/.
Run: COMMERCEFLOW_CONFIG=configs/<store>.yml streamlit run dashboard/app.py
"""

import os
import sys

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

import plotly.express as px
import streamlit as st

from dashboard.components.db import capability, quality_report, run_query, store

cfg = store()
st.set_page_config(page_title=f"CommerceFlow | {cfg.name}", layout="wide")
st.title(f"CommerceFlow: {cfg.name}")
st.caption("Store exports mapped onto the CommerceFlow data contract, validated, and modeled with dbt "
           "into a star schema. Use the sidebar for detailed pages, including the data-quality report.")

kpi = run_query("""
    SELECT
        count(*) AS orders,
        count(*) FILTER (WHERE order_status = 'delivered') AS delivered,
        strftime(min(order_purchase_at), '%Y-%m-%d') AS first_order,
        strftime(max(order_purchase_at), '%Y-%m-%d') AS last_order,
        sum(total_payment_amount) FILTER (WHERE order_status = 'delivered') AS revenue,
        avg(total_payment_amount) FILTER (WHERE order_status = 'delivered') AS aov,
        avg(is_on_time_delivery::INT) FILTER (
            WHERE order_status = 'delivered' AND order_delivered_customer_at IS NOT NULL
        ) AS on_time_rate
    FROM main_marts.fact_orders
""")
cust = run_query("""
    -- repeat = 2+ completed orders, among customers with at least one completed order
    SELECT count(*) AS customers,
           avg((total_delivered_orders > 1)::INT) AS repeat_rate
    FROM main_marts.dim_customers
    WHERE total_delivered_orders > 0
""")

if not kpi.empty and not cust.empty and kpi.iloc[0].orders:
    k, c = kpi.iloc[0], cust.iloc[0]
    sym = cfg.currency_symbol
    st.caption(f"{int(k.orders):,} orders from {k.first_order} to {k.last_order}, amounts in {cfg.currency_code}.")
    cols = st.columns(5)
    cols[0].metric("Orders", f"{int(k.orders):,}")
    cols[1].metric(f"Completed revenue ({cfg.currency_code})", f"{sym} {k.revenue / 1e6:,.2f}M")
    cols[2].metric("Avg order value", f"{sym} {k.aov:,.2f}")
    cols[3].metric("On-time delivery", f"{k.on_time_rate:.1%}" if capability("delivery_performance") else "n/a",
                   help=None if capability("delivery_performance") else "No delivery dates in this store's data")
    cols[4].metric("Repeat customers", f"{c.repeat_rate:.1%}",
                   help=f"Customers with 2+ completed orders, of {int(c.customers):,} who completed at least one")

    left, right = st.columns([2, 3])
    with left:
        if capability("review_analytics") and capability("delivery_performance"):
            st.markdown("### Late deliveries vs review scores")
            rev = run_query("""
                SELECT CASE WHEN is_on_time_delivery THEN 'On time' ELSE 'Late' END AS delivery,
                       round(avg(avg_review_score), 2) AS avg_review_score, count(*) AS orders
                FROM main_marts.fact_orders
                WHERE order_status = 'delivered' AND is_on_time_delivery IS NOT NULL
                  AND avg_review_score IS NOT NULL
                GROUP BY 1 ORDER BY 1 DESC
            """)
            fig = px.bar(rev, x="delivery", y="avg_review_score", text="avg_review_score",
                         range_y=[0, 5], labels={"delivery": "", "avg_review_score": "Avg review (1-5)"})
            st.plotly_chart(fig, width="stretch")
        else:
            st.markdown("### Top products by revenue")
            top = run_query("""
                SELECT product_id, coalesce(category_name_en, 'n/a') AS category, total_units_sold,
                       round(total_revenue_generated, 2) AS revenue
                FROM main_marts.dim_products ORDER BY total_revenue_generated DESC NULLS LAST LIMIT 10
            """)
            if (top["category"] == "n/a").all():
                top = top.drop(columns="category")       # this store has no product categories
            st.dataframe(top, width="stretch", hide_index=True)
    with right:
        trend = run_query("""
            SELECT d.year_month, sum(r.total_orders) AS orders
            FROM main_marts.agg_daily_revenue r
            JOIN main_marts.dim_date d ON r.order_date_key = d.date_key
            GROUP BY 1 ORDER BY 1
        """)
        st.plotly_chart(px.line(trend, x="year_month", y="orders", title="Monthly orders"), width="stretch")
        last_day = kpi.iloc[0].last_order
        if last_day and not last_day.endswith(("-28", "-29", "-30", "-31")):
            st.caption(f"The last month is partial: the data ends on {last_day}.")

    report = quality_report()
    if report:
        off = [c["what"] for c in report["capabilities"].values() if not c["enabled"]]
        if off:
            st.info("Not available for this store's data: " + "; ".join(off) +
                    ". See the Data Quality page for what to add to the export.")
else:
    st.info("Warehouse not built yet. Run `python -m commerceflow run --config configs/<store>.yml`.")
