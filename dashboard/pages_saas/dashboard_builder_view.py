"""
Saved Dashboard Builder & Visual Report Manager for CommerceFlow 3.0.
Create, customize, persist, and export executive dashboards with KPI scorecards and visual charts.
"""

import os
import json
import duckdb
import pandas as pd
import plotly.express as px
import streamlit as st
from saas.db import (
    save_dashboard,
    list_workspace_dashboards,
    get_dashboard,
    delete_dashboard,
    log_activity
)
from saas.workspace import list_workspace_datasets

def render_dashboard_builder_view(workspace_id: str, user_id: str, set_nav_page):
    """Renders the saved dashboard management and builder interface."""
    
    st.markdown("""
    <div style="margin-bottom: 1.5rem;">
        <h1 style="font-size: 2rem; font-weight: 800; color: #0F172A; letter-spacing: -0.02em; margin-bottom: 0.25rem;">
            Interactive Dashboards
        </h1>
        <p style="color: #64748B; font-size: 1rem; margin-top: 0;">
            Assemble KPI metrics, visual charts, and executive reports in one place.
        </p>
    </div>
    """, unsafe_allow_html=True)

    dashboards = list_workspace_dashboards(workspace_id)
    datasets = list_workspace_datasets(workspace_id)

    # Top Control Bar: Select Existing or Create New
    tab_view, tab_create = st.tabs(["📊 View & Present Dashboards", "➕ Create / Edit Dashboard"])

    # TAB 1: VIEW & PRESENT DASHBOARD
    with tab_view:
        if not dashboards:
            st.markdown("""
            <div class="cf-card" style="text-align: center; padding: 2.5rem; margin-top: 1rem;">
                <div style="font-size: 2.5rem; margin-bottom: 0.5rem;">📊</div>
                <div style="font-size: 1.25rem; font-weight: 700; color: #0F172A;">No Saved Dashboards Yet</div>
                <p style="color: #64748B; font-size: 0.95rem; margin-top: 0.25rem;">
                    Create your first dashboard to combine KPIs and visual charts into a shareable report.
                </p>
            </div>
            """, unsafe_allow_html=True)
            return

        dash_options = {d["id"]: d["name"] for d in dashboards}
        active_id = st.session_state.get("active_dashboard_id", dashboards[0]["id"])
        if active_id not in dash_options:
            active_id = dashboards[0]["id"]

        selected_id = st.selectbox(
            "Select Dashboard to View",
            options=list(dash_options.keys()),
            format_func=lambda x: dash_options[x],
            index=list(dash_options.keys()).index(active_id)
        )
        st.session_state["active_dashboard_id"] = selected_id

        dash_record = get_dashboard(selected_id, workspace_id)
        if not dash_record:
            st.error("Dashboard not found.")
            return

        config = json.loads(dash_record["config_json"])

        # Dashboard Title & Description
        st.markdown(f"""
        <div class="cf-card" style="border-left: 4px solid #4F46E5; padding: 1.5rem; margin-top: 1rem; margin-bottom: 1.5rem;">
            <div style="display: flex; justify-content: space-between; align-items: center;">
                <div>
                    <h2 style="font-size: 1.5rem; font-weight: 800; color: #0F172A; margin: 0;">{dash_record['name']}</h2>
                    <p style="color: #64748B; font-size: 0.95rem; margin-top: 0.25rem; margin-bottom: 0;">
                        {dash_record.get('description') or 'CommerceFlow Executive Visual Report'}
                    </p>
                </div>
                <span class="cf-badge cf-badge-success">Saved & Synced</span>
            </div>
        </div>
        """, unsafe_allow_html=True)

        # 1. Render KPI Cards
        kpis = config.get("kpis", [])
        if kpis:
            kpi_cols = st.columns(len(kpis))
            for i, kpi in enumerate(kpis):
                with kpi_cols[i]:
                    st.markdown(f"""
                    <div class="cf-metric-card" style="margin-bottom: 1rem;">
                        <div class="cf-metric-label">{kpi.get('label', 'Metric')}</div>
                        <div class="cf-metric-val" style="color: #4F46E5;">{kpi.get('value', '-')}</div>
                        <div class="cf-metric-hint" style="color: #64748B;">{kpi.get('hint', 'Calculated KPI')}</div>
                    </div>
                    """, unsafe_allow_html=True)

        # 2. Render Saved Charts Grid
        charts = config.get("charts", [])
        if charts:
            for idx, ch in enumerate(charts):
                ds_id = ch.get("dataset_id")
                # Find dataset storage
                ds = next((d for d in datasets if d["id"] == ds_id), None)
                if ds and os.path.exists(ds["storage_path"]):
                    try:
                        db = duckdb.connect()
                        sql = f"""
                            SELECT "{ch['compare_by']}", {ch['calculation']}("{ch['measure']}") as metric_value
                            FROM read_parquet('{ds['storage_path']}')
                            WHERE "{ch['compare_by']}" IS NOT NULL AND "{ch['measure']}" IS NOT NULL
                            GROUP BY "{ch['compare_by']}"
                            ORDER BY metric_value DESC
                            LIMIT 15;
                        """
                        df_ch = db.execute(sql).fetchdf()
                        db.close()

                        chart_type = ch.get("chart_type", "Bar Chart")
                        fig = None
                        if chart_type == "Line Chart":
                            fig = px.line(df_ch, x=ch['compare_by'], y="metric_value", markers=True)
                            fig.update_traces(line_color="#4F46E5")
                        elif chart_type == "Donut Chart":
                            fig = px.pie(df_ch, names=ch['compare_by'], values="metric_value", hole=0.45)
                        else:
                            fig = px.bar(df_ch, x=ch['compare_by'], y="metric_value", color="metric_value", color_continuous_scale=["#C7D2FE", "#4F46E5"])

                        fig.update_layout(
                            title=ch.get("name", f"{ch['measure']} by {ch['compare_by']}"),
                            paper_bgcolor="rgba(0,0,0,0)",
                            plot_bgcolor="rgba(0,0,0,0)",
                            margin=dict(l=20, r=20, t=40, b=30),
                            coloraxis_showscale=False
                        )
                        st.plotly_chart(fig, use_container_width=True)
                    except Exception as e:
                        st.warning(f"Unable to render chart '{ch.get('name')}': {e}")
                else:
                    st.info(f"Chart '{ch.get('name')}' is connected to dataset '{ds_id}' which was removed or updated.")
        else:
            st.info("💡 No charts added to this dashboard yet. Use the **Chart Builder** to add charts or configure below.")

        # Export & Actions Toolbar
        st.markdown("---")
        exp_col1, exp_col2, exp_col3 = st.columns(3)
        with exp_col1:
            st.download_button(
                label="📄 Export Dashboard Config (JSON)",
                data=json.dumps(config, indent=2),
                file_name=f"{dash_record['name'].replace(' ', '_')}_config.json",
                mime="application/json",
                use_container_width=True
            )
        with exp_col2:
            if st.button("📈 Open Chart Builder", use_container_width=True):
                set_nav_page("chart_builder")
        with exp_col3:
            if st.button("🗑️ Delete Dashboard", type="primary", use_container_width=True):
                delete_dashboard(selected_id, workspace_id)
                log_activity(workspace_id, "Dashboard Deleted", f"Deleted dashboard '{dash_record['name']}'", user_id=user_id)
                st.success(f"Deleted dashboard '{dash_record['name']}'.")
                st.rerun()

    # TAB 2: CREATE / EDIT DASHBOARD
    with tab_create:
        st.markdown("### 🛠️ Create or Customize Dashboard")
        
        # Template Selector
        st.markdown("<b>Quick Start Template:</b>", unsafe_allow_html=True)
        template_choice = st.selectbox(
            "Select a Pre-Built Template",
            ["Blank Custom Dashboard", "Sales & Revenue Performance", "Customer & Operational Health"]
        )

        with st.form("dashboard_builder_form"):
            dash_name = st.text_input("Dashboard Name", value="Sales Performance Executive Overview" if "Sales" in template_choice else "Executive Business Dashboard")
            dash_desc = st.text_area("Description", value="Key performance indicators, sales drivers, and regional trends.")

            st.markdown("<b>KPI Scorecards:</b>", unsafe_allow_html=True)
            kpi1_label = st.text_input("KPI 1 Label", value="Total Sales ($)")
            kpi1_val = st.text_input("KPI 1 Value", value="$348,920")

            kpi2_label = st.text_input("KPI 2 Label", value="Total Orders")
            kpi2_val = st.text_input("KPI 2 Value", value="1,842")

            kpi3_label = st.text_input("KPI 3 Label", value="Avg Order Value")
            kpi3_val = st.text_input("KPI 3 Value", value="$189.42")

            kpi4_label = st.text_input("KPI 4 Label", value="Net Margin")
            kpi4_val = st.text_input("KPI 4 Value", value="28.2%")

            save_submit = st.form_submit_button("💾 Save Dashboard to Workspace", use_container_width=True)

            if save_submit:
                if not dash_name.strip():
                    st.error("Please enter a dashboard name.")
                else:
                    kpis_list = [
                        {"label": kpi1_label, "value": kpi1_val, "hint": "Topline Metric"},
                        {"label": kpi2_label, "value": kpi2_val, "hint": "Volume Count"},
                        {"label": kpi3_label, "value": kpi3_val, "hint": "Basket Metric"},
                        {"label": kpi4_label, "value": kpi4_val, "hint": "Profitability Indicator"}
                    ]
                    new_conf = {
                        "title": dash_name.strip(),
                        "kpis": kpis_list,
                        "charts": []
                    }
                    res = save_dashboard(workspace_id, dash_name.strip(), dash_desc.strip(), json.dumps(new_conf))
                    log_activity(workspace_id, "Dashboard Created", f"Created '{dash_name.strip()}' with 4 KPI cards", user_id=user_id)
                    st.session_state["active_dashboard_id"] = res["id"]
                    st.success(f"🎉 Dashboard '{dash_name.strip()}' created successfully!")
                    st.rerun()
