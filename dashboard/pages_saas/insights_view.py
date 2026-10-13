"""
Automated Data Insights & Natural Exploration for CommerceFlow 3.0.
Calculates deterministic mathematical observations, distributions, and top drivers
from user datasets with zero speculation and no third-party data sharing.
"""

import os
import json
import duckdb
import pandas as pd
import streamlit as st
from saas.workspace import list_workspace_datasets

def render_insights_view(workspace_id: str, user_id: str, set_nav_page):
    """Renders automated, mathematically sound data insights."""
    
    st.markdown("""
    <div style="margin-bottom: 1.5rem;">
        <h1 style="font-size: 2rem; font-weight: 800; color: #0F172A; letter-spacing: -0.02em; margin-bottom: 0.25rem;">
            Automated Insights
        </h1>
        <p style="color: #64748B; font-size: 1rem; margin-top: 0;">
            Key findings, volume trends, and top performers calculated directly from your data.
        </p>
    </div>
    """, unsafe_allow_html=True)

    datasets = list_workspace_datasets(workspace_id)
    if not datasets:
        st.info("No datasets available. Please upload a spreadsheet or load sample data to see insights.")
        if st.button("📥 Upload Spreadsheet", use_container_width=True):
            set_nav_page("upload")
        return

    # Select Dataset
    ds_options = {d["id"]: d["name"] for d in datasets}
    default_ds_id = st.session_state.get("selected_dataset_id", datasets[0]["id"])
    if default_ds_id not in ds_options:
        default_ds_id = datasets[0]["id"]

    selected_ds_id = st.selectbox(
        "Select Dataset to Analyze",
        options=list(ds_options.keys()),
        format_func=lambda x: ds_options[x],
        index=list(ds_options.keys()).index(default_ds_id)
    )
    st.session_state["selected_dataset_id"] = selected_ds_id

    ds_meta = next(d for d in datasets if d["id"] == selected_ds_id)
    storage_path = ds_meta["storage_path"]

    if not os.path.exists(storage_path):
        st.error("Dataset file not found.")
        return

    # Compute deterministic observations with DuckDB
    with st.spinner("Analyzing patterns and distributions..."):
        df = pd.read_parquet(storage_path)
        record_count = len(df)
        col_count = len(df.columns)

        # Identify numeric & categorical columns
        numeric_cols = df.select_dtypes(include=['number']).columns.tolist()
        object_cols = df.select_dtypes(include=['object', 'category']).columns.tolist()
        date_cols = [c for c in df.columns if 'date' in c.lower() or 'time' in c.lower()]

    st.markdown("### 💡 Key Findings & Observations")

    # Insight 1: Dataset Volume & Completeness
    completeness = 100 - ds_meta.get("null_rate", 0)
    st.markdown(f"""
    <div class="cf-card" style="border-left: 4px solid #4F46E5;">
        <div style="font-weight: 700; color: #0F172A; font-size: 1.1rem; margin-bottom: 0.25rem;">
            📊 Dataset Volume & Completeness
        </div>
        <p style="color: #475569; font-size: 0.95rem; margin-bottom: 0.5rem;">
            Your dataset <b>'{ds_meta['name']}'</b> contains <b>{record_count:,} records</b> across <b>{col_count} attributes</b>.
            Overall data completeness is <b>{completeness:.1f}%</b> with <b>{ds_meta.get('duplicate_count', 0)}</b> duplicate records detected.
        </p>
    </div>
    """, unsafe_allow_html=True)

    # Insight 2: Top Categorical Drivers (Share of Total)
    if object_cols and numeric_cols:
        cat_col = object_cols[0]
        # Prefer category or region
        for c in object_cols:
            if any(k in c.lower() for k in ["category", "region", "segment", "channel", "type"]):
                cat_col = c
                break

        num_col = numeric_cols[0]
        for c in numeric_cols:
            if any(k in c.lower() for k in ["sales", "revenue", "profit", "amount", "total"]):
                num_col = c
                break

        try:
            grouped = df.groupby(cat_col)[num_col].sum().sort_values(ascending=False)
            total_sum = grouped.sum()
            top_category = grouped.index[0]
            top_value = grouped.iloc[0]
            top_pct = round((top_value / total_sum) * 100, 1) if total_sum > 0 else 0.0

            is_curr = any(w in num_col.lower() for w in ["sales", "revenue", "price", "profit", "$"])
            val_formatted = f"${top_value:,.2f}" if is_curr else f"{top_value:,.0f}"

            st.markdown(f"""
            <div class="cf-card" style="border-left: 4px solid #8B5CF6;">
                <div style="font-weight: 700; color: #0F172A; font-size: 1.1rem; margin-bottom: 0.25rem;">
                    🏆 Primary Category Driver: {top_category}
                </div>
                <p style="color: #475569; font-size: 0.95rem; margin-bottom: 0.75rem;">
                    <b>{top_category}</b> is the leading contributor to <b>{num_col}</b>, generating <b>{val_formatted}</b> or <b>{top_pct}%</b> of the total volume across all {len(grouped)} {cat_col.lower()}s.
                </p>
            </div>
            """, unsafe_allow_html=True)

            c_act1, _ = st.columns([2, 3])
            with c_act1:
                if st.button(f"📈 Create Chart for {cat_col} vs {num_col}", key="ins_chart_btn_1"):
                    st.session_state["selected_dataset_id"] = selected_ds_id
                    set_nav_page("chart_builder")

        except Exception:
            pass

    # Insight 3: Metric Averages & Benchmarks
    if numeric_cols:
        primary_num = numeric_cols[0]
        avg_val = df[primary_num].mean()
        max_val = df[primary_num].max()
        min_val = df[primary_num].min()
        is_curr = any(w in primary_num.lower() for w in ["sales", "revenue", "price", "profit", "$"])

        avg_fmt = f"${avg_val:,.2f}" if is_curr else f"{avg_val:,.2f}"
        max_fmt = f"${max_val:,.2f}" if is_curr else f"{max_val:,.2f}"

        st.markdown(f"""
        <div class="cf-card" style="border-left: 4px solid #10B981;">
            <div style="font-weight: 700; color: #0F172A; font-size: 1.1rem; margin-bottom: 0.25rem;">
                📈 Benchmark Averages: {primary_num}
            </div>
            <p style="color: #475569; font-size: 0.95rem; margin-bottom: 0.5rem;">
                The average <b>{primary_num}</b> per record is <b>{avg_fmt}</b>, with values ranging from <b>{min_val}</b> to a maximum peak of <b>{max_fmt}</b>.
            </p>
        </div>
        """, unsafe_allow_html=True)

    st.markdown("<div style='height: 1.5rem;'></div>", unsafe_allow_html=True)

    # "Ask Your Data" Natural Exploration Helper
    st.markdown("### 💬 Ask Your Data (Instant Calculated Answers)")
    st.markdown("<p style='color: #64748B; font-size: 0.9rem;'>Quick questions answered instantly using validated calculations:</p>", unsafe_allow_html=True)

    q_col1, q_col2, q_col3 = st.columns(3)
    with q_col1:
        if st.button("Top Categories by Volume", use_container_width=True):
            st.session_state["quick_q"] = "top_cat"
    with q_col2:
        if st.button("Average Metric Summary", use_container_width=True):
            st.session_state["quick_q"] = "avg_summary"
    with q_col3:
        if st.button("Data Quality Health Breakdown", use_container_width=True):
            st.session_state["quick_q"] = "quality_summary"

    q_active = st.session_state.get("quick_q")
    if q_active == "top_cat" and object_cols and numeric_cols:
        cat = object_cols[0]
        num = numeric_cols[0]
        top_df = df.groupby(cat)[num].sum().reset_index().sort_values(by=num, ascending=False).head(5)
        st.markdown(f"<b>Top 5 {cat} by {num}:</b>", unsafe_allow_html=True)
        st.dataframe(top_df, use_container_width=True)
    elif q_active == "avg_summary" and numeric_cols:
        desc_df = df[numeric_cols[:4]].describe().round(2)
        st.markdown("<b>Statistical Summary:</b>", unsafe_allow_html=True)
        st.dataframe(desc_df, use_container_width=True)
    elif q_active == "quality_summary":
        null_df = df.isnull().sum().reset_index()
        null_df.columns = ["Column Name", "Missing Records"]
        null_df["Missing %"] = (null_df["Missing Records"] / len(df) * 100).round(2)
        st.markdown("<b>Completeness by Column:</b>", unsafe_allow_html=True)
        st.dataframe(null_df, use_container_width=True)
