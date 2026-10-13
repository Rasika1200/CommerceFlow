"""
My Data Management & Dataset Library for CommerceFlow 3.0.
Search, preview, download, rename, and delete uploaded datasets with full tenant authorization.
"""

import os
import pandas as pd
import streamlit as st
from saas.workspace import list_workspace_datasets, delete_workspace_dataset
from saas.db import log_activity, get_db_connection

def render_my_data_view(workspace_id: str, user_id: str, set_nav_page):
    """Renders the dataset library and management page."""
    
    st.markdown("""
    <div style="margin-bottom: 1.5rem;">
        <h1 style="font-size: 2rem; font-weight: 800; color: #0F172A; letter-spacing: -0.02em; margin-bottom: 0.25rem;">
            My Data Library
        </h1>
        <p style="color: #64748B; font-size: 1rem; margin-top: 0;">
            Manage, inspect, and download your uploaded spreadsheets and datasets.
        </p>
    </div>
    """, unsafe_allow_html=True)

    datasets = list_workspace_datasets(workspace_id)

    if not datasets:
        st.markdown("""
        <div class="cf-card" style="text-align: center; padding: 3rem 1rem;">
            <div style="font-size: 2.5rem; margin-bottom: 0.5rem;">📂</div>
            <div style="font-size: 1.25rem; font-weight: 700; color: #0F172A;">No datasets in this workspace yet</div>
            <p style="color: #64748B; font-size: 0.95rem; margin-top: 0.25rem;">Upload your first CSV or Excel file to get started.</p>
        </div>
        """, unsafe_allow_html=True)
        if st.button("📥 Upload New Spreadsheet", use_container_width=True):
            set_nav_page("upload")
        return

    # Search & Filter Controls
    c_search, c_sort = st.columns([3, 2])
    with c_search:
        search_query = st.text_input("🔍 Search Datasets", placeholder="Type dataset or filename...")
    with c_sort:
        sort_by = st.selectbox("Sort By", ["Upload Date (Newest)", "Upload Date (Oldest)", "Record Count (High to Low)", "Name (A-Z)"])

    filtered_ds = datasets
    if search_query:
        q = search_query.lower()
        filtered_ds = [d for d in filtered_ds if q in d["name"].lower() or q in d["original_filename"].lower()]

    if sort_by == "Upload Date (Newest)":
        filtered_ds.sort(key=lambda x: x["uploaded_at"], reverse=True)
    elif sort_by == "Upload Date (Oldest)":
        filtered_ds.sort(key=lambda x: x["uploaded_at"])
    elif sort_by == "Record Count (High to Low)":
        filtered_ds.sort(key=lambda x: x["record_count"], reverse=True)
    elif sort_by == "Name (A-Z)":
        filtered_ds.sort(key=lambda x: x["name"].lower())

    st.markdown(f"<div style='color: #64748B; font-size: 0.85rem; margin-bottom: 1rem;'>Showing {len(filtered_ds)} of {len(datasets)} dataset(s)</div>", unsafe_allow_html=True)

    # Dataset Cards
    for ds in filtered_ds:
        with st.container():
            st.markdown(f"""
            <div class="cf-card" style="margin-bottom: 1rem;">
                <div style="display: flex; justify-content: space-between; align-items: flex-start; margin-bottom: 0.75rem;">
                    <div>
                        <div style="font-size: 1.15rem; font-weight: 700; color: #0F172A;">{ds['name']}</div>
                        <div style="color: #64748B; font-size: 0.85rem; margin-top: 0.15rem;">
                            Original File: <b>{ds['original_filename']}</b> • Uploaded: {ds['uploaded_at'][:10]}
                        </div>
                    </div>
                    <span class="cf-badge cf-badge-info">{ds['file_format'].upper()}</span>
                </div>
                <div style="display: flex; gap: 2rem; color: #475569; font-size: 0.9rem; margin-bottom: 0.5rem; flex-wrap: wrap;">
                    <div>📊 <b>{ds['record_count']:,}</b> rows</div>
                    <div>📋 <b>{ds['column_count']}</b> columns</div>
                    <div>🛡️ <b>{100 - ds['null_rate']:.1f}%</b> completeness</div>
                    <div>🔁 <b>{ds['duplicate_count']}</b> duplicates</div>
                </div>
            </div>
            """, unsafe_allow_html=True)

            # Action Toolbar for each dataset
            b1, b2, b3, b4 = st.columns(4)
            with b1:
                if st.button(f"📈 Analyze in Charts", key=f"btn_chart_{ds['id']}", use_container_width=True):
                    st.session_state["selected_dataset_id"] = ds["id"]
                    set_nav_page("chart_builder")
            with b2:
                if st.button(f"💡 View Insights", key=f"btn_insight_{ds['id']}", use_container_width=True):
                    st.session_state["selected_dataset_id"] = ds["id"]
                    set_nav_page("insights")
            with b3:
                # Download CSV
                storage_path = ds["storage_path"]
                if os.path.exists(storage_path):
                    df_ds = pd.read_parquet(storage_path)
                    csv_data = df_ds.to_csv(index=False).encode('utf-8')
                    st.download_button(
                        label="⬇️ Download CSV",
                        data=csv_data,
                        file_name=f"{ds['name'].replace(' ', '_')}.csv",
                        mime="text/csv",
                        key=f"dl_{ds['id']}",
                        use_container_width=True
                    )
            with b4:
                # Rename / Delete Expanders
                pass

            # Dataset Operations: Preview, Rename, Delete
            with st.expander(f"⚙️ Manage & Preview '{ds['name']}'"):
                tab_prev, tab_ren, tab_del = st.tabs(["Preview Data", "Rename Dataset", "Delete Dataset"])
                
                with tab_prev:
                    if os.path.exists(ds["storage_path"]):
                        df_preview = pd.read_parquet(ds["storage_path"]).head(20)
                        st.dataframe(df_preview, use_container_width=True)
                    else:
                        st.warning("Data file not found on disk.")

                with tab_ren:
                    new_name = st.text_input("New Display Name", value=ds["name"], key=f"ren_input_{ds['id']}")
                    if st.button("Save Name", key=f"save_ren_{ds['id']}"):
                        if new_name.strip():
                            conn = get_db_connection()
                            cursor = conn.cursor()
                            cursor.execute("UPDATE datasets SET name = ? WHERE id = ? AND workspace_id = ?", (new_name.strip(), ds["id"], workspace_id))
                            conn.commit()
                            conn.close()
                            st.success(f"Renamed dataset to '{new_name.strip()}'")
                            st.rerun()

                with tab_del:
                    st.warning("⚠️ Deleting this dataset is permanent and will remove associated charts and storage.")
                    confirm_del = st.checkbox(f"Yes, permanently delete '{ds['name']}'", key=f"conf_del_{ds['id']}")
                    if confirm_del and st.button("Confirm Delete", key=f"do_del_{ds['id']}", type="primary"):
                        try:
                            delete_workspace_dataset(user_id, workspace_id, ds["id"])
                            log_activity(workspace_id, "Dataset Deleted", f"Deleted dataset '{ds['name']}'", user_id=user_id, status="Completed")
                            st.success(f"Deleted '{ds['name']}'.")
                            st.rerun()
                        except Exception as e:
                            st.error(f"Failed to delete: {e}")

            st.markdown("<div style='height: 0.5rem;'></div>", unsafe_allow_html=True)
