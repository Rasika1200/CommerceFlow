"""
Guided 4-Step Dataset Upload & Quality Profiling Experience for CommerceFlow 3.0.
1. Upload -> 2. Preview -> 3. Visual Data Quality -> 4. Ingest & Explore.
"""

import os
import tempfile
import pandas as pd
import streamlit as st
from saas.ingest import GeneralizedIngestionEngine
from saas.worker import submit_background_job
from saas.db import log_activity

def render_upload_view(workspace_id: str, user_id: str, set_nav_page):
    """Renders the guided 4-step dataset uploader."""
    
    st.markdown("""
    <div style="margin-bottom: 1.5rem;">
        <h1 style="font-size: 2rem; font-weight: 800; color: #0F172A; letter-spacing: -0.02em; margin-bottom: 0.25rem;">
            Upload & Profile Spreadsheet
        </h1>
        <p style="color: #64748B; font-size: 1rem; margin-top: 0;">
            Import your CSV or Excel files with automated data quality verification.
        </p>
    </div>
    """, unsafe_allow_html=True)

    # Guided Step Indicator
    current_step = st.session_state.get("upload_step", 1)
    
    s1_class = "cf-step-active" if current_step == 1 else ""
    s2_class = "cf-step-active" if current_step == 2 else ""
    s3_class = "cf-step-active" if current_step == 3 else ""
    s4_class = "cf-step-active" if current_step == 4 else ""

    st.markdown(f"""
    <div style="display: flex; gap: 0.5rem; margin-bottom: 1.5rem; flex-wrap: wrap;">
        <div class="cf-step-pill {s1_class}">1. Select File</div>
        <div class="cf-step-pill {s2_class}">2. Preview Data</div>
        <div class="cf-step-pill {s3_class}">3. Data Quality</div>
        <div class="cf-step-pill {s4_class}">4. Start Exploring</div>
    </div>
    """, unsafe_allow_html=True)

    # STEP 1: Upload File
    st.markdown("### 📥 Step 1: Upload Your Spreadsheet")
    st.markdown("""
    <div style="color: #64748B; font-size: 0.9rem; margin-bottom: 0.75rem;">
        Supported file formats: <b>.csv</b>, <b>.xlsx</b>, <b>.xls</b> • Maximum file size: <b>50 MB</b>
    </div>
    """, unsafe_allow_html=True)

    uploaded_file = st.file_uploader(
        "Choose a CSV or Excel file",
        type=["csv", "xlsx", "xls"],
        label_visibility="collapsed"
    )

    if not uploaded_file:
        st.session_state["upload_step"] = 1
        st.info("💡 Drag and drop your file above or click **Browse files** to get started.")
        return

    # Parse and Cache DataFrame in session_state for steps 2 & 3
    if "uploaded_file_name" not in st.session_state or st.session_state["uploaded_file_name"] != uploaded_file.name:
        try:
            if uploaded_file.name.endswith(".csv"):
                df_preview = pd.read_csv(uploaded_file, low_memory=False)
            else:
                df_preview = pd.read_excel(uploaded_file)
            st.session_state["cached_df"] = df_preview
            st.session_state["uploaded_file_name"] = uploaded_file.name
            st.session_state["upload_step"] = 2
        except Exception as e:
            st.error(f"Unable to read file: {e}")
            return

    df = st.session_state.get("cached_df")
    if df is None or df.empty:
        st.error("The selected file is empty. Please choose a file with data.")
        return

    file_size_kb = len(uploaded_file.getvalue()) / 1024
    size_str = f"{file_size_kb:.1f} KB" if file_size_kb < 1024 else f"{(file_size_kb/1024):.2f} MB"

    st.markdown("---")

    # STEP 2: Preview
    st.markdown("### 🔍 Step 2: Dataset Preview & Naming")
    
    col_name, col_meta = st.columns([3, 2])
    with col_name:
        default_name = os.path.splitext(uploaded_file.name)[0].replace("_", " ").title()
        dataset_display_name = st.text_input("Dataset Display Name", value=default_name)
    with col_meta:
        st.markdown(f"""
        <div style="background: #F8FAFC; border: 1px solid #E2E8F0; border-radius: 8px; padding: 0.75rem 1rem; margin-top: 1.5rem;">
            <b>{len(df):,}</b> rows • <b>{len(df.columns)}</b> columns • <b>{size_str}</b>
        </div>
        """, unsafe_allow_html=True)

    st.markdown("<b>First 10 Rows Preview:</b>", unsafe_allow_html=True)
    st.dataframe(df.head(10), use_container_width=True)

    # Detected Types Summary
    with st.expander("🔎 View Detected Column Types"):
        col_type_df = pd.DataFrame({
            "Column Name": df.columns,
            "Detected Type": [str(t) for t in df.dtypes],
            "Sample Value": [str(df[c].dropna().iloc[0]) if not df[c].dropna().empty else "None" for c in df.columns]
        })
        st.dataframe(col_type_df, use_container_width=True)

    st.markdown("---")

    # STEP 3: Data Quality Analysis
    st.markdown("### 🛡️ Step 3: Automated Data Quality Health Check")
    
    null_counts = df.isnull().sum()
    total_nulls = int(null_counts.sum())
    total_cells = len(df) * len(df.columns)
    null_rate = round((total_nulls / total_cells) * 100, 2) if total_cells > 0 else 0.0
    duplicate_count = int(df.duplicated().sum())
    duplicate_rate = round((duplicate_count / len(df)) * 100, 2) if len(df) > 0 else 0.0

    # Calculate standard Health Quality Score (0 - 100)
    quality_score = max(0, min(100, round(100 - (null_rate * 1.5) - (duplicate_rate * 2.0))))
    grade = "A+" if quality_score >= 95 else ("A" if quality_score >= 85 else ("B" if quality_score >= 70 else "Needs Review"))

    qc1, qc2, qc3, qc4 = st.columns(4)
    with qc1:
        st.markdown(f"""
        <div class="cf-score-box">
            <div class="cf-score-number">{quality_score}/100</div>
            <div class="cf-score-label">Quality Score ({grade})</div>
        </div>
        """, unsafe_allow_html=True)
    with qc2:
        badge_style = "cf-badge-success" if total_nulls == 0 else "cf-badge-warning"
        st.markdown(f"""
        <div class="cf-score-box">
            <div class="cf-score-number" style="color: {'#10B981' if total_nulls == 0 else '#D97706'};">{total_nulls:,}</div>
            <div class="cf-score-label">Missing Values ({null_rate}%)</div>
        </div>
        """, unsafe_allow_html=True)
    with qc3:
        st.markdown(f"""
        <div class="cf-score-box">
            <div class="cf-score-number" style="color: {'#10B981' if duplicate_count == 0 else '#D97706'};">{duplicate_count:,}</div>
            <div class="cf-score-label">Duplicate Rows ({duplicate_rate}%)</div>
        </div>
        """, unsafe_allow_html=True)
    with qc4:
        st.markdown(f"""
        <div class="cf-score-box">
            <div class="cf-score-number" style="color: #4F46E5;">{len(df.columns)}</div>
            <div class="cf-score-label">Total Columns</div>
        </div>
        """, unsafe_allow_html=True)

    # Human-Friendly Quality Summary
    if total_nulls == 0 and duplicate_count == 0:
        st.success(f"✨ Excellent data quality! Your dataset contains {len(df):,} clean rows with zero missing values or duplicate records.")
    else:
        observations = []
        if total_nulls > 0:
            cols_with_nulls = [c for c in df.columns if null_counts[c] > 0]
            observations.append(f"{total_nulls:,} cells ({null_rate}%) have missing data in columns: {', '.join(cols_with_nulls[:3])}.")
        if duplicate_count > 0:
            observations.append(f"{duplicate_count:,} duplicate rows were identified.")
        st.warning(f"💡 Quality Notice: {' '.join(observations)} CommerceFlow can still process this file safely.")

    st.markdown("---")

    # STEP 4: Start Exploring / Process Dataset
    st.markdown("### 🚀 Step 4: Process & Start Exploring")

    if st.button("💾 Ingest & Save Dataset to Workspace", key="confirm_ingest_btn", use_container_width=True):
        with st.spinner("Saving dataset, generating Parquet storage, and indexing..."):
            with tempfile.NamedTemporaryFile(suffix=os.path.splitext(uploaded_file.name)[1], delete=False) as tmp:
                tmp.write(uploaded_file.getvalue())
                tmp_path = tmp.name

            try:
                engine = GeneralizedIngestionEngine(workspace_id=workspace_id)
                res = engine.process_file_upload(
                    file_path=tmp_path,
                    original_filename=uploaded_file.name,
                    dataset_name=dataset_display_name or default_name
                )
                
                # Asynchronously submit background transformation job
                submit_background_job(workspace_id, res["dataset_id"])

                # Log activity
                log_activity(
                    workspace_id=workspace_id,
                    action="Dataset Uploaded",
                    description=f"Ingested '{res['name']}' ({res['record_count']:,} rows, {res['column_count']} cols)",
                    user_id=user_id,
                    status="Completed"
                )

                st.session_state["last_ingested_dataset_id"] = res["dataset_id"]
                st.session_state["selected_dataset_id"] = res["dataset_id"]
                st.session_state["upload_step"] = 4
                
                st.balloons()
                st.success(f"🎉 '{res['name']}' is ready! You can now explore insights, build charts, or add it to a dashboard.")
            except Exception as e:
                st.error(f"Error saving dataset: {e}")
            finally:
                if os.path.exists(tmp_path):
                    os.remove(tmp_path)

    # Post-Upload Action Buttons
    if st.session_state.get("upload_step") == 4:
        c_a1, c_a2, c_a3 = st.columns(3)
        with c_a1:
            if st.button("📊 Create Charts with this Data", use_container_width=True):
                set_nav_page("chart_builder")
        with c_a2:
            if st.button("💡 Explore Automated Insights", use_container_width=True):
                set_nav_page("insights")
        with c_a3:
            if st.button("📂 View in My Data Library", use_container_width=True):
                set_nav_page("my_data")
