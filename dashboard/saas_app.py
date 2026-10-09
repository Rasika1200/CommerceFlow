"""
CommerceFlow 2.0 Self-Service SaaS Portal & Analytics Dashboard.
Integrated Streamlit interface for multi-tenant workspace management,
dataset uploads, background job telemetry, and dynamic Plotly chart building.
"""

import os
import sys
import json
import pandas as pd
import streamlit as st
import plotly.express as px

# Ensure project root is on sys.path
ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from saas.auth import register_user, authenticate_user
from saas.workspace import create_workspace, get_user_workspaces, list_workspace_datasets, delete_workspace_dataset
from saas.ingest import GeneralizedIngestionEngine
from saas.worker import submit_background_job, get_job_status
from saas.analytics import query_tenant_analytics
from saas.metrics import get_platform_product_analytics

def render_saas_portal():
    st.markdown("""
    <style>
        .saas-header {
            background: linear-gradient(90deg, #1e293b, #312e81);
            padding: 1.5rem;
            border-radius: 12px;
            margin-bottom: 1.5rem;
            color: #ffffff;
        }
        .saas-card {
            background: rgba(30, 41, 59, 0.7);
            border: 1px solid rgba(255, 255, 255, 0.1);
            padding: 1.25rem;
            border-radius: 10px;
            margin-bottom: 1rem;
        }
    </style>
    """, unsafe_allow_html=True)

    # Session State Initialization for Auth
    if "authenticated" not in st.session_state:
        st.session_state["authenticated"] = False
    if "user_id" not in st.session_state:
        st.session_state["user_id"] = None
    if "user_email" not in st.session_state:
        st.session_state["user_email"] = None
    if "active_workspace_id" not in st.session_state:
        st.session_state["active_workspace_id"] = None

    # Sidebar Authentication & Workspace Switcher
    st.sidebar.markdown("## 🔐 CommerceFlow 2.0 SaaS")
    
    if not st.session_state["authenticated"]:
        auth_mode = st.sidebar.radio("Account Access", ["Sign In", "Create Account"])
        if auth_mode == "Sign In":
            with st.sidebar.form("login_form"):
                email = st.text_input("Email")
                password = st.text_input("Password", type="password")
                submit = st.form_submit_button("Sign In")
                if submit:
                    try:
                        res = authenticate_user(email, password)
                        st.session_state["authenticated"] = True
                        st.session_state["user_id"] = res["user_id"]
                        st.session_state["user_email"] = res["email"]
                        st.session_state["active_workspace_id"] = res["default_workspace_id"]
                        st.sidebar.success("Successfully signed in!")
                        st.rerun()
                    except Exception as e:
                        st.sidebar.error(str(e))
        else:
            with st.sidebar.form("register_form"):
                reg_name = st.text_input("Full Name")
                reg_email = st.text_input("Email")
                reg_password = st.text_input("Password", type="password")
                reg_submit = st.form_submit_button("Register Account")
                if reg_submit:
                    try:
                        res = register_user(reg_email, reg_password, reg_name)
                        st.session_state["authenticated"] = True
                        st.session_state["user_id"] = res["user_id"]
                        st.session_state["user_email"] = res["email"]
                        st.session_state["active_workspace_id"] = res["default_workspace_id"]
                        st.sidebar.success("Account created successfully!")
                        st.rerun()
                    except Exception as e:
                        st.sidebar.error(str(e))
    else:
        st.sidebar.info(f"Logged in as: **{st.session_state['user_email']}**")
        workspaces = get_user_workspaces(st.session_state["user_id"])
        ws_options = {w["name"]: w["id"] for w in workspaces}
        
        if ws_options:
            selected_ws_name = st.sidebar.selectbox(
                "Active Workspace",
                list(ws_options.keys()),
                index=0
            )
            st.session_state["active_workspace_id"] = ws_options[selected_ws_name]

        with st.sidebar.expander("➕ Create Workspace"):
            new_ws_name = st.text_input("Workspace Name")
            if st.button("Create"):
                if new_ws_name:
                    ws_res = create_workspace(new_ws_name, st.session_state["user_id"])
                    st.session_state["active_workspace_id"] = ws_res["workspace_id"]
                    st.success("Workspace created!")
                    st.rerun()

        if st.sidebar.button("Sign Out"):
            st.session_state["authenticated"] = False
            st.session_state["user_id"] = None
            st.session_state["user_email"] = None
            st.session_state["active_workspace_id"] = None
            st.rerun()

    # Main SaaS Dashboard UI
    st.markdown("""
    <div class="saas-header">
        <h2>🚀 CommerceFlow 2.0 Self-Service SaaS Platform</h2>
        <p>Upload CSV or Excel datasets, configure profiling rules, run background transformations, and build custom visual dashboards.</p>
    </div>
    """, unsafe_allow_html=True)

    if not st.session_state["authenticated"]:
        st.warning("👈 Please **Sign In** or **Create an Account** in the sidebar to access your workspace.")
        
        # Public Platform Telemetry Card
        st.markdown("### 📊 Platform Public Telemetry")
        p_metrics = get_platform_product_analytics()
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Active Users", p_metrics["active_users_count"])
        c2.metric("Active Workspaces", p_metrics["active_workspaces_count"])
        c3.metric("Uploaded Datasets", p_metrics["total_datasets_uploaded"])
        c4.metric("Job Success Rate", f"{p_metrics['job_success_rate_pct']}%")
        return

    # Authenticated SaaS Portal Tabs
    tab1, tab2, tab3, tab4 = st.tabs([
        "📥 1. Dataset Uploader",
        "📊 2. Self-Service Analytics",
        "⚡ 3. Background Jobs",
        "🌐 4. Platform Analytics"
    ])

    ws_id = st.session_state["active_workspace_id"]

    # Tab 1: Dataset Upload & Profiling
    with tab1:
        st.subheader("Upload & Profile New Dataset")
        uploaded_file = st.file_uploader("Choose a CSV or Excel file", type=["csv", "xlsx", "xls"])
        ds_custom_name = st.text_input("Dataset Display Name (Optional)")

        if uploaded_file and st.button("Process & Ingest Dataset"):
            with st.spinner("Profiling dataset, checking schema, and saving Parquet..."):
                # Save temp file
                import tempfile
                temp_dir = tempfile.mkdtemp()
                temp_path = os.path.join(temp_dir, uploaded_file.name)
                with open(temp_path, "wb") as f:
                    f.write(uploaded_file.getbuffer())

                try:
                    engine = GeneralizedIngestionEngine(workspace_id=ws_id)
                    res = engine.process_file_upload(temp_path, uploaded_file.name, ds_custom_name)
                    st.success(f"Successfully processed dataset '{res['name']}' ({res['record_count']} rows, {res['column_count']} cols)!")

                    # Submit background transform job
                    submit_background_job(ws_id, res["dataset_id"])
                    
                    st.json(res["schema"])
                except Exception as e:
                    st.error(f"Ingestion Error: {e}")
                finally:
                    import shutil
                    shutil.rmtree(temp_dir, ignore_errors=True)

        st.markdown("---")
        st.subheader("Workspace Datasets")
        datasets = list_workspace_datasets(ws_id)
        if datasets:
            df_ds = pd.DataFrame(datasets)
            st.dataframe(df_ds[["id", "name", "original_filename", "record_count", "column_count", "null_rate", "uploaded_at"]], use_container_width=True)

            del_id = st.selectbox("Select Dataset to Delete", [d["id"] for d in datasets], format_func=lambda x: f"{x} ({next(d['name'] for d in datasets if d['id'] == x)})")
            if st.button("Delete Selected Dataset", type="primary"):
                delete_workspace_dataset(st.session_state["user_id"], ws_id, del_id)
                st.success(f"Deleted dataset '{del_id}'")
                st.rerun()
        else:
            st.info("No datasets uploaded yet in this workspace.")

    # Tab 2: Self-Service Visual Analytics
    with tab2:
        st.subheader("Dynamic Visual Analytics Builder")
        datasets = list_workspace_datasets(ws_id)
        if not datasets:
            st.info("Please upload a dataset first in Tab 1.")
        else:
            selected_ds_id = st.selectbox(
                "Select Dataset to Query",
                [d["id"] for d in datasets],
                format_func=lambda x: next(d["name"] for d in datasets if d["id"] == x)
            )
            
            # Fetch dataset schema
            ds_meta = next(d for d in datasets if d["id"] == selected_ds_id)
            schema = json.loads(ds_meta["schema_json"])
            columns = list(schema.keys())

            col_g, col_a, col_f = st.columns(3)
            with col_g:
                group_col = st.selectbox("Group By Column", ["None"] + columns)
            with col_a:
                agg_col = st.selectbox("Aggregate Column", ["None"] + columns)
            with col_f:
                agg_func = st.selectbox("Function", ["SUM", "AVG", "COUNT", "MIN", "MAX"])

            if st.button("Execute Analytics Query"):
                try:
                    res = query_tenant_analytics(
                        workspace_id=ws_id,
                        dataset_id=selected_ds_id,
                        group_by_col=group_col if group_col != "None" else None,
                        agg_col=agg_col if agg_col != "None" else None,
                        agg_func=agg_func
                    )
                    st.code(res["query_sql"], language="sql")
                    df_res = pd.DataFrame(res["results"])
                    
                    st.dataframe(df_res, use_container_width=True)

                    if group_col != "None" and agg_col != "None" and not df_res.empty:
                        fig = px.bar(
                            df_res,
                            x=group_col,
                            y="metric_value",
                            title=f"{agg_func}({agg_col}) by {group_col}",
                            color="metric_value",
                            color_continuous_scale="Viridis"
                        )
                        fig.update_layout(template="plotly_dark", paper_bgcolor="rgba(0,0,0,0)")
                        st.plotly_chart(fig, use_container_width=True)
                except Exception as e:
                    st.error(f"Query Error: {e}")

    # Tab 3: Background Jobs
    with tab3:
        st.subheader("Background Processing Telemetry")
        from saas.db import get_db_connection
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM jobs WHERE workspace_id = ? ORDER BY created_at DESC", (ws_id,))
        jobs = [dict(r) for r in cursor.fetchall()]
        conn.close()

        if jobs:
            st.dataframe(pd.DataFrame(jobs), use_container_width=True)
        else:
            st.info("No background jobs recorded for this workspace.")

    # Tab 4: Platform Telemetry
    with tab4:
        st.subheader("Platform Operational Metrics")
        p_metrics = get_platform_product_analytics()
        st.json(p_metrics)
