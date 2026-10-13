"""
Personalized User Home Dashboard for CommerceFlow 3.0.
Displays personalized welcome, summary KPI cards, quick actions,
recent datasets and dashboards, or friendly empty-state onboarding.
"""

import streamlit as st
import pandas as pd
from saas.workspace import list_workspace_datasets
from saas.db import list_workspace_dashboards, get_workspace_activities
from saas.sample_data import load_sample_dataset_into_workspace

def render_home_view(user_info: dict, active_workspace_id: str, set_nav_page):
    """Renders the personalized user home dashboard."""
    user_name = user_info.get("full_name") or user_info.get("email", "User").split("@")[0].capitalize()
    
    # Header Banner
    st.markdown(f"""
    <div style="margin-bottom: 1.5rem;">
        <h1 style="font-size: 2.1rem; font-weight: 800; color: #0F172A; letter-spacing: -0.02em; margin-bottom: 0.25rem;">
            Welcome back, {user_name}!
        </h1>
        <p style="color: #64748B; font-size: 1.05rem; margin-top: 0;">
            Ready to discover something new in your data?
        </p>
    </div>
    """, unsafe_allow_html=True)

    # Fetch Workspace Assets
    datasets = list_workspace_datasets(active_workspace_id)
    dashboards = list_workspace_dashboards(active_workspace_id)
    activities = get_workspace_activities(active_workspace_id, limit=5)

    # Calculate Total Storage / Rows
    total_records = sum(d.get("record_count", 0) for d in datasets)
    storage_mb = sum(
        (d.get("record_count", 0) * d.get("column_count", 0) * 8) / (1024 * 1024)
        for d in datasets
    )
    storage_display = f"{storage_mb:.2f} MB" if storage_mb >= 0.1 else f"{total_records:,} rows"

    # 4 Summary Metric Cards
    c1, c2, c3, c4 = st.columns(4)
    with c1:
        st.markdown(f"""
        <div class="cf-metric-card">
            <div class="cf-metric-label">My Datasets</div>
            <div class="cf-metric-val">{len(datasets)}</div>
            <div class="cf-metric-hint">Active spreadsheets</div>
        </div>
        """, unsafe_allow_html=True)
    with c2:
        st.markdown(f"""
        <div class="cf-metric-card">
            <div class="cf-metric-label">My Dashboards</div>
            <div class="cf-metric-val">{len(dashboards)}</div>
            <div class="cf-metric-hint">Saved visual reports</div>
        </div>
        """, unsafe_allow_html=True)
    with c3:
        latest_act = activities[0]["action"] if activities else "None"
        st.markdown(f"""
        <div class="cf-metric-card">
            <div class="cf-metric-label">Recent Activity</div>
            <div class="cf-metric-val" style="font-size: 1.3rem; margin-top: 0.4rem;">{latest_act}</div>
            <div class="cf-metric-hint">{len(activities)} recent events</div>
        </div>
        """, unsafe_allow_html=True)
    with c4:
        st.markdown(f"""
        <div class="cf-metric-card">
            <div class="cf-metric-label">Storage Used</div>
            <div class="cf-metric-val">{storage_display}</div>
            <div class="cf-metric-hint">Isolated tenant storage</div>
        </div>
        """, unsafe_allow_html=True)

    st.markdown("<div style='height: 1.5rem;'></div>", unsafe_allow_html=True)

    # Quick Action Bar
    st.markdown("### ⚡ Quick Actions")
    qa1, qa2, qa3, qa4 = st.columns(4)
    with qa1:
        if st.button("📥 Upload New Data", use_container_width=True):
            set_nav_page("upload")
    with qa2:
        if st.button("📊 Create Dashboard", use_container_width=True):
            set_nav_page("dashboards")
    with qa3:
        if st.button("📈 Build Chart", use_container_width=True):
            set_nav_page("chart_builder")
    with qa4:
        if st.button("🧪 Try Sample Data", use_container_width=True):
            with st.spinner("Generating and loading sample business dataset..."):
                load_sample_dataset_into_workspace(active_workspace_id, user_info.get("id"))
                st.success("Sample Retail & E-Commerce dataset loaded successfully!")
                st.rerun()

    st.markdown("<div style='height: 1.5rem;'></div>", unsafe_allow_html=True)

    # If workspace has NO datasets, render welcoming onboarding empty state
    if not datasets:
        st.markdown("""
        <div class="cf-card" style="text-align: center; padding: 3rem 2rem; border: 2px dashed #CBD5E1; background: #FFFFFF;">
            <div style="font-size: 3rem; margin-bottom: 0.75rem;">🌱</div>
            <h2 style="font-size: 1.5rem; font-weight: 800; color: #0F172A; margin-bottom: 0.5rem;">
                Your data journey starts here.
            </h2>
            <p style="color: #64748B; font-size: 1rem; max-width: 500px; margin: 0 auto 1.5rem auto;">
                Upload your first CSV or Excel spreadsheet, or explore our preloaded sample dataset to see what CommerceFlow can do.
            </p>
        </div>
        """, unsafe_allow_html=True)
        
        col_es1, col_es2 = st.columns(2)
        with col_es1:
            if st.button("📁 Upload Your Spreadsheet", key="es_upload_btn", use_container_width=True):
                set_nav_page("upload")
        with col_es2:
            if st.button("✨ Load Sample Retail Data", key="es_sample_btn", use_container_width=True):
                with st.spinner("Setting up demo data..."):
                    load_sample_dataset_into_workspace(active_workspace_id, user_info.get("id"))
                    st.success("Loaded! Explore your charts now.")
                    st.rerun()
        return

    # Two-Column Section: Recent Datasets & Recent Dashboards
    col_ds, col_db = st.columns(2)

    with col_ds:
        st.markdown("### 📁 Recent Datasets")
        for ds in datasets[:4]:
            st.markdown(f"""
            <div class="cf-card" style="padding: 1rem; margin-bottom: 0.75rem;">
                <div style="display: flex; justify-content: space-between; align-items: flex-start;">
                    <div>
                        <div style="font-weight: 700; color: #0F172A; font-size: 1rem;">{ds['name']}</div>
                        <div style="color: #64748B; font-size: 0.8rem; margin-top: 0.15rem;">
                            {ds['record_count']:,} rows • {ds['column_count']} columns • {ds['file_format'].upper()}
                        </div>
                    </div>
                    <span class="cf-badge cf-badge-success">Ready</span>
                </div>
            </div>
            """, unsafe_allow_html=True)
            if st.button(f"Analyze '{ds['name']}'", key=f"open_ds_{ds['id']}", use_container_width=True):
                st.session_state["selected_dataset_id"] = ds["id"]
                set_nav_page("chart_builder")

    with col_db:
        st.markdown("### 📊 Saved Dashboards")
        if dashboards:
            for dash in dashboards[:4]:
                st.markdown(f"""
                <div class="cf-card" style="padding: 1rem; margin-bottom: 0.75rem;">
                    <div style="display: flex; justify-content: space-between; align-items: flex-start;">
                        <div>
                            <div style="font-weight: 700; color: #0F172A; font-size: 1rem;">{dash['name']}</div>
                            <div style="color: #64748B; font-size: 0.8rem; margin-top: 0.15rem;">
                                {dash.get('description') or 'Custom visual report'}
                            </div>
                        </div>
                        <span class="cf-badge cf-badge-info">Active</span>
                    </div>
                </div>
                """, unsafe_allow_html=True)
                if st.button(f"View '{dash['name']}'", key=f"open_dash_{dash['id']}", use_container_width=True):
                    st.session_state["active_dashboard_id"] = dash["id"]
                    set_nav_page("dashboards")
        else:
            st.info("No saved dashboards yet. Click 'Create Dashboard' above to build one!")
