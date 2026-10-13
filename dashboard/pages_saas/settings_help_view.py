"""
Settings and Help Center Views for CommerceFlow 3.0.
Workspace settings, account info, theme appearance, and non-technical user guides.
"""

import streamlit as st
from saas.db import get_db_connection

def render_settings_view(user_info: dict, active_workspace_id: str, set_theme_mode):
    """Renders user settings and workspace preferences."""
    
    st.markdown("""
    <div style="margin-bottom: 1.5rem;">
        <h1 style="font-size: 2rem; font-weight: 800; color: #0F172A; letter-spacing: -0.02em; margin-bottom: 0.25rem;">
            Account & Workspace Settings
        </h1>
        <p style="color: #64748B; font-size: 1rem; margin-top: 0;">
            Manage your profile, workspace preferences, and application appearance.
        </p>
    </div>
    """, unsafe_allow_html=True)

    tab_profile, tab_ws, tab_app = st.tabs(["👤 Profile Information", "🏢 Workspace Settings", "🎨 Appearance & Theme"])

    with tab_profile:
        st.markdown("### Profile Details")
        st.text_input("Full Name", value=user_info.get("full_name", "CommerceFlow User"), disabled=True)
        st.text_input("Email Address", value=user_info.get("email", "user@example.com"), disabled=True)
        st.info("🔒 Account security is active. Passwords are encrypted using salted PBKDF2-HMAC-SHA256.")

    with tab_ws:
        st.markdown("### Active Workspace")
        conn = get_db_connection()
        c = conn.cursor()
        c.execute("SELECT name FROM workspaces WHERE id = ?", (active_workspace_id,))
        row = c.fetchone()
        ws_name = row["name"] if row else "Default Workspace"
        conn.close()

        new_ws_name = st.text_input("Workspace Name", value=ws_name)
        if st.button("Update Workspace Name"):
            if new_ws_name.strip():
                conn = get_db_connection()
                c = conn.cursor()
                c.execute("UPDATE workspaces SET name = ? WHERE id = ?", (new_ws_name.strip(), active_workspace_id))
                conn.commit()
                conn.close()
                st.success(f"Workspace renamed to '{new_ws_name.strip()}'!")
                st.rerun()

        st.markdown("---")
        st.markdown("<b>Data Retention & Storage:</b>", unsafe_allow_html=True)
        st.markdown("<p style='color: #64748B; font-size: 0.9rem;'>All datasets and Parquet tables are strictly isolated to your tenant directory. Deleting a dataset removes both metadata and physical files immediately.</p>", unsafe_allow_html=True)

    with tab_app:
        st.markdown("### Application Theme")
        current_theme = st.session_state.get("dark_mode", False)
        theme_choice = st.radio(
            "Interface Color Theme",
            ["Light Mode (Clean White & Slate)", "Dark Mode (Deep Slate & Indigo)"],
            index=1 if current_theme else 0
        )
        is_dark = "Dark Mode" in theme_choice
        if is_dark != current_theme:
            st.session_state["dark_mode"] = is_dark
            st.rerun()


def render_help_view():
    """Renders non-technical Help Center and FAQ."""
    
    st.markdown("""
    <div style="margin-bottom: 1.5rem;">
        <h1 style="font-size: 2rem; font-weight: 800; color: #0F172A; letter-spacing: -0.02em; margin-bottom: 0.25rem;">
            Help Center & Guides
        </h1>
        <p style="color: #64748B; font-size: 1rem; margin-top: 0;">
            Simple walkthroughs to help you get the most out of CommerceFlow.
        </p>
    </div>
    """, unsafe_allow_html=True)

    with st.expander("🚀 Getting Started in 3 Minutes", expanded=True):
        st.markdown("""
        1. **Upload your spreadsheet:** Go to **My Data** or click **Upload New Data** from Home. Drag and drop your `.csv` or `.xlsx` file.
        2. **Review your Data Quality:** CommerceFlow instantly identifies missing values, duplicate rows, and column types.
        3. **Build your first Chart:** In **Chart Builder**, choose a column to compare (like Region or Product) and a measure (like Sales or Units).
        4. **Save to a Dashboard:** Pin your chart to an interactive dashboard to view KPI cards and trends together.
        """)

    with st.expander("📁 Uploading CSV & Excel Files"):
        st.markdown("""
        - Supported extensions: `.csv`, `.xlsx`, `.xls`
        - Maximum file size: **50 MB**
        - Tips for clean uploads:
          - Ensure the first row contains descriptive column headers (e.g., `Order Date`, `Revenue`, `Customer Segment`).
          - Standard date formats (e.g., `YYYY-MM-DD` or `MM/DD/YYYY`) are detected automatically.
        """)

    with st.expander("🛡️ Understanding Data Quality & Quality Score"):
        st.markdown("""
        - **Quality Score (0-100):** A calculated metric showing the cleanliness of your spreadsheet based on completeness and uniqueness.
        - **Completeness:** The percentage of table cells that contain valid, non-blank values.
        - **Duplicate Rows:** Rows where every single column matches an existing record.
        """)

    with st.expander("📈 Creating Charts Without Code"):
        st.markdown("""
        - **Compare By:** The category or time dimension you want to group by (e.g., *Product Category* or *Order Date*).
        - **Measure:** The numeric column you want to analyze (e.g., *Total Sales* or *Profit*).
        - **Calculation:**
          - *Total (Sum):* Adds all numbers together.
          - *Average (Mean):* Computes the average value per transaction.
          - *Count:* Counts how many rows or occurrences exist.
        """)

    with st.expander("❓ Frequently Asked Questions (FAQ)"):
        st.markdown("""
        **Q: Does CommerceFlow share my data with third parties or external AI models?**
        *A: No. All analytics calculations are executed in an isolated, tenant-partitioned DuckDB engine inside your workspace.*

        **Q: Can I download my charts or clean datasets?**
        *A: Yes! You can download original/clean CSV files from My Data, and download charts directly as PNG images or HTML files.*

        **Q: What if my spreadsheet contains invalid dates or blank values?**
        *A: CommerceFlow handles missing values safely during calculations so your charts won't crash or break.*
        """)
