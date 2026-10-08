"""
CommerceFlow: Production-Grade Cloud Data Engineering & Analytics Dashboard.
"""

import streamlit as st

st.set_page_config(
    page_title="CommerceFlow | Analytics & Engineering Platform",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS styling for dark mode, cards, glassmorphism, and visual polish
st.markdown("""
<style>
    /* Dark theme & global styling */
    .stApp {
        background: linear-gradient(135deg, #0f172a 0%, #1e1b4b 50%, #0f172a 100%);
        color: #f8fafc;
        font-family: 'Inter', system-ui, -apple-system, sans-serif;
    }
    
    /* Header hero banner */
    .hero-container {
        background: rgba(30, 41, 59, 0.7);
        backdrop-filter: blur(16px);
        border: 1px solid rgba(255, 255, 255, 0.1);
        border-radius: 16px;
        padding: 2.5rem;
        margin-bottom: 2rem;
        box-shadow: 0 20deg 25px -5px rgba(0, 0, 0, 0.5);
    }
    
    .hero-title {
        font-size: 2.5rem;
        font-weight: 800;
        background: linear-gradient(90deg, #38bdf8, #818cf8, #c084fc);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        margin-bottom: 0.5rem;
    }
    
    .hero-subtitle {
        color: #94a3b8;
        font-size: 1.1rem;
        line-height: 1.6;
    }

    /* Metric Cards */
    .metric-card {
        background: rgba(30, 41, 59, 0.6);
        backdrop-filter: blur(12px);
        border: 1px solid rgba(255, 255, 255, 0.08);
        border-radius: 12px;
        padding: 1.25rem;
        transition: transform 0.2s ease, border-color 0.2s ease;
    }
    
    .metric-card:hover {
        transform: translateY(-2px);
        border-color: rgba(99, 102, 241, 0.4);
    }

    .metric-label {
        font-size: 0.875rem;
        color: #94a3b8;
        font-weight: 500;
        text-transform: uppercase;
        letter-spacing: 0.05em;
    }

    .metric-value {
        font-size: 1.875rem;
        font-weight: 700;
        color: #f8fafc;
        margin-top: 0.25rem;
    }

    .metric-delta {
        font-size: 0.85rem;
        margin-top: 0.25rem;
        font-weight: 600;
    }
    
    .delta-positive { color: #34d399; }
    .delta-negative { color: #f87171; }
</style>
""", unsafe_allow_html=True)

st.markdown("""
<div class="hero-container">
    <div class="hero-title">CommerceFlow Platform</div>
    <div class="hero-subtitle">
        Production-Grade Cloud Data Engineering & Real-Time Analytics Platform.<br/>
        Ingesting, validating, transforming (dbt Core), and monitoring Olist Brazilian E-Commerce data.
    </div>
</div>
""", unsafe_allow_html=True)

# Navigation Cards
col1, col2, col3 = st.columns(3)

with col1:
    st.markdown("""
    ### 📊 Executive Overview
    High-level business KPIs including total revenue, order count, average order value, and top categories.
    """)
    if st.button("Go to Executive Overview", key="nav_exec"):
        st.switch_page("pages/1_Executive_Overview.py")

with col2:
    st.markdown("""
    ### 💰 Revenue Analytics
    Detailed revenue breakdown by month, geography, payment methods, and AOV growth trends.
    """)
    if st.button("Go to Revenue Analytics", key="nav_rev"):
        st.switch_page("pages/2_Revenue_Analytics.py")

with col3:
    st.markdown("""
    ### 👥 Customer Analytics
    Cohort retention, customer lifetime value (LTV), repeat purchase rate, and RFM metrics.
    """)
    if st.button("Go to Customer Analytics", key="nav_cust"):
        st.switch_page("pages/3_Customer_Analytics.py")

col4, col5 = st.columns(2)

with col4:
    st.markdown("""
    ### 📦 Product Analytics
    Top selling SKUs, category sales velocity, rating breakdown, and seller delivery speeds.
    """)
    if st.button("Go to Product Analytics", key="nav_prod"):
        st.switch_page("pages/4_Product_Analytics.py")

with col5:
    st.markdown("""
    ### ⚡ Pipeline Monitoring
    Data quality test status, ingestion latency, throughput, error quarantine log, and SLA tracking.
    """)
    if st.button("Go to Pipeline Monitoring", key="nav_pipe"):
        st.switch_page("pages/5_Pipeline_Monitoring.py")

st.markdown("---")
st.info("💡 **Tip:** Use the sidebar on the left to navigate through pages or click any button above.")
