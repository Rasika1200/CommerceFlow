"""
CommerceFlow 2.0: Multi-Tenant SaaS & Data Engineering Platform.
"""

import sys
import os

# Ensure repository root is on sys.path so 'dashboard' and 'saas' packages can be imported
ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

import streamlit as st

try:
    from dashboard.saas_app import render_saas_portal
except ImportError:
    from saas_app import render_saas_portal

st.set_page_config(
    page_title="CommerceFlow 2.0 | Data Platform & SaaS Portal",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS styling for dark mode, cards, glassmorphism, and visual polish
st.markdown("""
<style>
    .stApp {
        background: linear-gradient(135deg, #0f172a 0%, #1e1b4b 50%, #0f172a 100%);
        color: #f8fafc;
        font-family: 'Inter', system-ui, -apple-system, sans-serif;
    }
    
    .hero-container {
        background: rgba(30, 41, 59, 0.7);
        backdrop-filter: blur(16px);
        border: 1px solid rgba(255, 255, 255, 0.1);
        border-radius: 16px;
        padding: 2rem;
        margin-bottom: 1.5rem;
        box-shadow: 0 20px 25px -5px rgba(0, 0, 0, 0.5);
    }
    
    .hero-title {
        font-size: 2.2rem;
        font-weight: 800;
        background: linear-gradient(90deg, #38bdf8, #818cf8, #c084fc);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        margin-bottom: 0.5rem;
    }
    
    .hero-subtitle {
        color: #94a3b8;
        font-size: 1.05rem;
        line-height: 1.5;
    }
</style>
""", unsafe_allow_html=True)

# Navigation Mode Switcher
st.sidebar.markdown("## ⚙️ Platform Mode")
app_mode = st.sidebar.radio(
    "Select Interface Mode",
    ["🚀 SaaS Portal 2.0 (Self-Service)", "📊 Olist Benchmark Platform"]
)

if app_mode == "🚀 SaaS Portal 2.0 (Self-Service)":
    render_saas_portal()
else:
    st.markdown("""
    <div class="hero-container">
        <div class="hero-title">CommerceFlow Benchmark Platform</div>
        <div class="hero-subtitle">
            Enterprise Cloud Data Engineering Platform.<br/>
            Ingesting, validating, transforming (dbt Core), and monitoring 100k+ Olist E-Commerce records.
        </div>
    </div>
    """, unsafe_allow_html=True)

    col1, col2, col3 = st.columns(3)

    with col1:
        st.markdown("### 📊 Executive Overview")
        if st.button("Go to Executive Overview", key="nav_exec"):
            st.switch_page("pages/1_Executive_Overview.py")

    with col2:
        st.markdown("### 💰 Revenue Analytics")
        if st.button("Go to Revenue Analytics", key="nav_rev"):
            st.switch_page("pages/2_Revenue_Analytics.py")

    with col3:
        st.markdown("### 👥 Customer Analytics")
        if st.button("Go to Customer Analytics", key="nav_cust"):
            st.switch_page("pages/3_Customer_Analytics.py")

    col4, col5 = st.columns(2)

    with col4:
        st.markdown("### 📦 Product Analytics")
        if st.button("Go to Product Analytics", key="nav_prod"):
            st.switch_page("pages/4_Product_Analytics.py")

    with col5:
        st.markdown("### ⚡ Pipeline Monitoring")
        if st.button("Go to Pipeline Monitoring", key="nav_pipe"):
            st.switch_page("pages/5_Pipeline_Monitoring.py")

    st.markdown("---")
    st.info("💡 Use the sidebar to switch between the **Olist Enterprise Benchmark** and the **CommerceFlow 2.0 Self-Service SaaS Portal**.")
