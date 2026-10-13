"""
No-Code Chart Builder & Smart Visual Analytics for CommerceFlow 3.0.
Converts user spreadsheet columns into interactive Plotly visualizations
with smart recommendations, date grouping, currency formatting, and zero technical jargon.
"""

import os
import json
import pandas as pd
import duckdb
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from saas.workspace import list_workspace_datasets
from saas.analytics import query_tenant_analytics
from saas.db import log_activity, list_workspace_dashboards, get_dashboard, save_dashboard

def render_chart_builder_view(workspace_id: str, user_id: str, set_nav_page):
    """Renders the friendly No-Code Analytics & Chart Builder."""
    
    st.markdown("""
    <div style="margin-bottom: 1.5rem;">
        <h1 style="font-size: 2rem; font-weight: 800; color: #0F172A; letter-spacing: -0.02em; margin-bottom: 0.25rem;">
            Create Your Chart
        </h1>
        <p style="color: #64748B; font-size: 1rem; margin-top: 0;">
            Choose what you want to explore, and CommerceFlow will create the visualization.
        </p>
    </div>
    """, unsafe_allow_html=True)

    datasets = list_workspace_datasets(workspace_id)
    if not datasets:
        st.info("No datasets available yet. Please upload a spreadsheet or load sample data.")
        if st.button("📥 Upload a Spreadsheet", use_container_width=True):
            set_nav_page("upload")
        return

    # STEP 1: Select Dataset
    ds_options = {d["id"]: f"{d['name']} ({d['record_count']:,} rows)" for d in datasets}
    default_ds_id = st.session_state.get("selected_dataset_id", datasets[0]["id"])
    if default_ds_id not in ds_options:
        default_ds_id = datasets[0]["id"]

    selected_ds_id = st.selectbox(
        "1. Select Dataset",
        options=list(ds_options.keys()),
        format_func=lambda x: ds_options[x],
        index=list(ds_options.keys()).index(default_ds_id)
    )
    st.session_state["selected_dataset_id"] = selected_ds_id

    # Load Dataset Schema & Preview
    ds_meta = next(d for d in datasets if d["id"] == selected_ds_id)
    schema = json.loads(ds_meta["schema_json"])
    all_columns = list(schema.keys())

    # Detect Column Types (Numeric, Dates, Categorical)
    storage_path = ds_meta["storage_path"]
    sample_df = pd.read_parquet(storage_path).head(100) if os.path.exists(storage_path) else pd.DataFrame()

    numeric_cols = []
    date_cols = []
    category_cols = []

    for col in all_columns:
        dtype = schema[col]["dtype"].lower()
        if "int" in dtype or "float" in dtype or "double" in dtype:
            numeric_cols.append(col)
        elif "date" in dtype or "time" in dtype or "timestamp" in dtype:
            date_cols.append(col)
        else:
            # Check sample values to see if it might be date
            sample_val = str(schema[col].get("sample_value", ""))
            if len(sample_val) >= 8 and ("-" in sample_val or "/" in sample_val) and any(c.isdigit() for c in sample_val):
                date_cols.append(col)
            else:
                category_cols.append(col)

    if not numeric_cols:
        numeric_cols = all_columns
    if not category_cols:
        category_cols = all_columns

    st.markdown("---")

    # STEP 2: Choose What to Compare
    st.markdown("### 2. Choose What to Explore")
    
    col_dim, col_meas, col_calc = st.columns(3)
    
    # Smart default column selection
    default_dim_idx = 0
    if category_cols:
        # Prefer category like 'Product Category', 'Region', 'Category'
        for i, c in enumerate(category_cols + date_cols):
            if any(k in c.lower() for k in ["category", "region", "segment", "country", "status", "date"]):
                default_dim_idx = i
                break

    dimension_options = category_cols + date_cols
    with col_dim:
        compare_by = st.selectbox(
            "Compare By (Group / Category)",
            dimension_options,
            index=min(default_dim_idx, len(dimension_options) - 1)
        )

    # Date Grouping Option if Date column selected
    is_date_col = compare_by in date_cols
    date_granularity = "Month"
    if is_date_col:
        date_granularity = st.selectbox(
            "Date Grouping",
            ["Day", "Week", "Month", "Quarter", "Year"],
            index=2  # Default Month
        )

    default_meas_idx = 0
    if numeric_cols:
        for i, c in enumerate(numeric_cols):
            if any(k in c.lower() for k in ["sales", "revenue", "profit", "amount", "price", "total", "units"]):
                default_meas_idx = i
                break

    with col_meas:
        measure = st.selectbox(
            "Measure (Value / Metric)",
            numeric_cols,
            index=min(default_meas_idx, len(numeric_cols) - 1)
        )

    with col_calc:
        calc_choice = st.selectbox(
            "Calculation",
            ["Total (Sum)", "Average (Mean)", "Count (Records)", "Maximum", "Minimum"]
        )

    calc_func_map = {
        "Total (Sum)": "SUM",
        "Average (Mean)": "AVG",
        "Count (Records)": "COUNT",
        "Maximum": "MAX",
        "Minimum": "MIN"
    }
    agg_func = calc_func_map[calc_choice]

    st.markdown("---")

    # STEP 3: Smart Chart Recommendation & Selector
    st.markdown("### 3. Choose Chart Type")

    # Smart Recommendation Logic
    recommended_type = "Bar Chart"
    if is_date_col:
        recommended_type = "Line Chart"
    elif "count" in calc_choice.lower() or len(sample_df[compare_by].unique()) <= 6:
        recommended_type = "Donut Chart"

    st.markdown(f"<div style='color: #4F46E5; font-size: 0.88rem; font-weight: 600; margin-bottom: 0.5rem;'>✨ Recommended for this selection: {recommended_type}</div>", unsafe_allow_html=True)

    chart_types = ["Bar Chart", "Line Chart", "Area Chart", "Donut Chart", "Scatter Plot", "Summary Table"]
    chart_idx = chart_types.index(recommended_type) if recommended_type in chart_types else 0
    
    selected_chart_type = st.selectbox("Chart Style", chart_types, index=chart_idx)

    # Optional Filters and Sorting
    with st.expander("⚙️ Refine & Format Options (Sorting, Top N, Currency)"):
        f1, f2, f3 = st.columns(3)
        with f1:
            sort_order = st.selectbox("Sort Order", ["Highest Value First", "Lowest Value First", "Category A-Z"])
        with f2:
            top_n = st.selectbox("Limit Categories", ["Top 10", "Top 5", "Top 20", "All Categories"], index=0)
        with f3:
            # Check if measure name implies currency
            is_currency = any(w in measure.lower() for w in ["sales", "revenue", "price", "profit", "cost", "amount", "$"])
            format_currency = st.checkbox("Format as Currency ($)", value=is_currency)

    limit_val = 10 if top_n == "Top 10" else (5 if top_n == "Top 5" else (20 if top_n == "Top 20" else 200))

    st.markdown("---")

    # STEP 4: Generate Chart
    if st.button("📊 Generate Chart", type="primary", use_container_width=True):
        st.session_state["chart_generated"] = True

    if st.session_state.get("chart_generated", False):
        try:
            with st.spinner("Calculating metrics in DuckDB..."):
                # Connect to Parquet and run analytical query
                db = duckdb.connect()
                table_ref = f"read_parquet('{storage_path}')"

                dim_expr = f'"{compare_by}"'
                if is_date_col:
                    if date_granularity == "Month":
                        dim_expr = f"strftime(try_cast(\"{compare_by}\" as timestamp), '%Y-%m')"
                    elif date_granularity == "Year":
                        dim_expr = f"strftime(try_cast(\"{compare_by}\" as timestamp), '%Y')"
                    elif date_granularity == "Quarter":
                        dim_expr = f"strftime(try_cast(\"{compare_by}\" as timestamp), '%Y-Q') || quarter(try_cast(\"{compare_by}\" as timestamp))"
                    elif date_granularity == "Week":
                        dim_expr = f"strftime(try_cast(\"{compare_by}\" as timestamp), '%Y-W%W')"
                    else:
                        dim_expr = f"strftime(try_cast(\"{compare_by}\" as timestamp), '%Y-%m-%d')"

                sql = f"""
                    SELECT {dim_expr} as "{compare_by}", {agg_func}("{measure}") as metric_value
                    FROM {table_ref}
                    WHERE "{compare_by}" IS NOT NULL AND "{measure}" IS NOT NULL
                    GROUP BY 1
                    ORDER BY {'metric_value DESC' if sort_order == 'Highest Value First' else ('metric_value ASC' if sort_order == 'Lowest Value First' else f'"{compare_by}" ASC')}
                    LIMIT {limit_val};
                """

                df_chart = db.execute(sql).fetchdf()
                db.close()

            if df_chart.empty:
                st.warning("No data found for this selection.")
                return

            # Display Chart Header
            chart_title = f"{calc_choice.split()[0]} of {measure} by {compare_by}"
            st.markdown(f"""
            <div style="display: flex; justify-content: space-between; align-items: center; margin-top: 1rem; margin-bottom: 0.5rem;">
                <h3 style="margin: 0; font-weight: 700; color: #0F172A;">{chart_title}</h3>
                <span class="cf-badge cf-badge-info">{len(df_chart)} data points</span>
            </div>
            """, unsafe_allow_html=True)

            # Render Selected Plotly Chart
            fig = None
            colors = ["#4F46E5", "#7C3AED", "#2563EB", "#059669", "#D97706", "#DC2626", "#8B5CF6"]

            if selected_chart_type == "Bar Chart":
                fig = px.bar(
                    df_chart,
                    x=compare_by,
                    y="metric_value",
                    title="",
                    color="metric_value",
                    color_continuous_scale=["#C7D2FE", "#4F46E5"]
                )
            elif selected_chart_type == "Line Chart":
                fig = px.line(
                    df_chart,
                    x=compare_by,
                    y="metric_value",
                    title="",
                    markers=True,
                    line_shape="spline"
                )
                fig.update_traces(line_color="#4F46E5", line_width=3, marker_size=7)
            elif selected_chart_type == "Area Chart":
                fig = px.area(
                    df_chart,
                    x=compare_by,
                    y="metric_value",
                    title=""
                )
                fig.update_traces(line_color="#4F46E5")
            elif selected_chart_type == "Donut Chart":
                fig = px.pie(
                    df_chart,
                    names=compare_by,
                    values="metric_value",
                    hole=0.45,
                    color_discrete_sequence=px.colors.qualitative.Prism
                )
            elif selected_chart_type == "Scatter Plot":
                fig = px.scatter(
                    df_chart,
                    x=compare_by,
                    y="metric_value",
                    size="metric_value",
                    color=compare_by
                )

            if fig:
                fig.update_layout(
                    paper_bgcolor="rgba(0,0,0,0)",
                    plot_bgcolor="rgba(0,0,0,0)",
                    margin=dict(l=20, r=20, t=20, b=40),
                    font=dict(family="Inter, sans-serif", color="#334155"),
                    coloraxis_showscale=False
                )
                st.plotly_chart(fig, use_container_width=True)

            # Formatted Data Table View
            st.markdown("<b>Your Results Summary:</b>", unsafe_allow_html=True)
            df_disp = df_chart.copy()
            if format_currency:
                df_disp["metric_value"] = df_disp["metric_value"].apply(lambda v: f"${v:,.2f}" if pd.notnull(v) else "$0.00")
            else:
                df_disp["metric_value"] = df_disp["metric_value"].apply(lambda v: f"{v:,.2f}" if isinstance(v, float) else f"{v:,}")
            
            df_disp.columns = [compare_by, f"{calc_choice.split()[0]} {measure}"]
            st.dataframe(df_disp, use_container_width=True)

            # Actions: Save Chart to Dashboard
            st.markdown("---")
            st.markdown("### 📌 Save to Dashboard")
            
            dashboards = list_workspace_dashboards(workspace_id)
            c_dash_sel, c_dash_btn = st.columns([3, 1])
            
            dash_options = {d["id"]: d["name"] for d in dashboards}
            if dash_options:
                with c_dash_sel:
                    target_dash_id = st.selectbox("Select Target Dashboard", list(dash_options.keys()), format_func=lambda x: dash_options[x])
                with c_dash_btn:
                    if st.button("Save Chart", key="save_chart_to_dash_btn"):
                        dash_record = get_dashboard(target_dash_id, workspace_id)
                        conf = json.loads(dash_record["config_json"]) if dash_record else {"title": "Dashboard", "kpis": [], "charts": []}
                        
                        new_chart_def = {
                            "name": chart_title,
                            "dataset_id": selected_ds_id,
                            "compare_by": compare_by,
                            "measure": measure,
                            "calculation": agg_func,
                            "chart_type": selected_chart_type
                        }
                        conf.setdefault("charts", []).append(new_chart_def)
                        save_dashboard(workspace_id, dash_record["name"], dash_record.get("description", ""), json.dumps(conf), dashboard_id=target_dash_id)
                        log_activity(workspace_id, "Chart Added", f"Added '{chart_title}' to dashboard '{dash_record['name']}'", user_id=user_id)
                        st.success(f"Saved chart to '{dash_record['name']}'!")
            else:
                st.info("No dashboard created yet. Go to **Dashboards** to create one.")

            # Collapsible Advanced Details for Technical Users (SQL / schema)
            with st.expander("🛠️ Advanced Details (Generated SQL & Execution Plan)"):
                st.markdown("<p style='color: #64748B; font-size: 0.85rem;'>The SQL below is generated dynamically and executed read-only against your isolated tenant Parquet storage in DuckDB.</p>", unsafe_allow_html=True)
                st.code(sql.strip(), language="sql")

        except Exception as e:
            st.error(f"We couldn't analyze this column because its format wasn't recognized. Please choose another column or review your data. (Details: {str(e)})")
