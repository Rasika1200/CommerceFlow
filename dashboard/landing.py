"""
CommerceFlow 3.0 Public SaaS Landing Page.
Modern, high-conversion landing page presenting value proposition, workflow,
key features, interactive preview mockup, and frictionless entry into Demo mode or Sign Up.
"""

import streamlit as st

def render_landing_page(on_get_started, on_try_demo, on_sign_in):
    """Renders the public Commercial SaaS Landing Page."""
    
    # Top Navigation Bar
    nav_col1, nav_col2, nav_col3 = st.columns([4, 2, 2])
    with nav_col1:
        st.markdown("""
        <div style="display: flex; align-items: center; gap: 0.6rem; margin-top: 0.4rem;">
            <span style="font-size: 1.8rem;">⚡</span>
            <div>
                <span style="font-size: 1.35rem; font-weight: 800; letter-spacing: -0.02em; color: #4F46E5;">CommerceFlow</span>
                <span style="font-size: 0.75rem; background: #EEF2FF; color: #4F46E5; padding: 2px 8px; border-radius: 9999px; margin-left: 6px; font-weight: 600;">3.0</span>
            </div>
        </div>
        """, unsafe_allow_html=True)
    with nav_col2:
        if st.button("Try Demo", key="nav_demo_btn"):
            on_try_demo()
    with nav_col3:
        if st.button("Sign In", key="nav_signin_btn"):
            on_sign_in()

    st.markdown("<div style='height: 1.5rem;'></div>", unsafe_allow_html=True)

    # Hero Section
    st.markdown("""
    <div class="cf-hero">
        <div class="cf-hero-title">Your data. Beautifully understood.</div>
        <div class="cf-hero-sub">
            Turn spreadsheets into interactive dashboards and meaningful insights in minutes. No coding required.
        </div>
    </div>
    """, unsafe_allow_html=True)

    # Hero Action Buttons
    c_btn1, c_space, c_btn2 = st.columns([3, 1, 3])
    with c_btn1:
        if st.button("🚀 Get Started Free", key="hero_get_started", use_container_width=True):
            on_get_started()
    with c_btn2:
        if st.button("✨ Try Interactive Demo", key="hero_try_demo", use_container_width=True):
            on_try_demo()

    st.markdown("<div style='height: 2rem;'></div>", unsafe_allow_html=True)

    # Application Preview Mockup Card
    st.markdown("""
    <div class="cf-card" style="border: 1px solid #C7D2FE; background: #FFFFFF; padding: 2rem; border-radius: 16px;">
        <div style="display: flex; justify-content: space-between; align-items: center; border-bottom: 1px solid #F1F5F9; padding-bottom: 1rem; margin-bottom: 1.25rem;">
            <div>
                <span style="font-weight: 700; font-size: 1.15rem; color: #1E293B;">Sales & Growth Executive Dashboard</span>
                <span style="font-size: 0.8rem; color: #64748B; margin-left: 0.5rem;">• Global_Retail_Sales.xlsx</span>
            </div>
            <span class="cf-badge cf-badge-success">Data Quality: 100% Verified</span>
        </div>
        <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(180px, 1fr)); gap: 1rem; margin-bottom: 1.5rem;">
            <div style="background: #F8FAFC; border: 1px solid #E2E8F0; border-radius: 10px; padding: 1rem;">
                <div style="font-size: 0.75rem; font-weight: 600; color: #64748B; text-transform: uppercase;">Total Sales</div>
                <div style="font-size: 1.6rem; font-weight: 800; color: #4F46E5;">$348,920</div>
                <div style="font-size: 0.75rem; color: #10B981; font-weight: 600;">↑ 14.2% vs previous period</div>
            </div>
            <div style="background: #F8FAFC; border: 1px solid #E2E8F0; border-radius: 10px; padding: 1rem;">
                <div style="font-size: 0.75rem; font-weight: 600; color: #64748B; text-transform: uppercase;">Total Orders</div>
                <div style="font-size: 1.6rem; font-weight: 800; color: #1E293B;">1,842</div>
                <div style="font-size: 0.75rem; color: #64748B;">Validated transactions</div>
            </div>
            <div style="background: #F8FAFC; border: 1px solid #E2E8F0; border-radius: 10px; padding: 1rem;">
                <div style="font-size: 0.75rem; font-weight: 600; color: #64748B; text-transform: uppercase;">Avg Order Value</div>
                <div style="font-size: 1.6rem; font-weight: 800; color: #1E293B;">$189.42</div>
                <div style="font-size: 0.75rem; color: #10B981; font-weight: 600;">Healthy basket size</div>
            </div>
            <div style="background: #F8FAFC; border: 1px solid #E2E8F0; border-radius: 10px; padding: 1rem;">
                <div style="font-size: 0.75rem; font-weight: 600; color: #64748B; text-transform: uppercase;">Gross Profit</div>
                <div style="font-size: 1.6rem; font-weight: 800; color: #10B981;">$98,410</div>
                <div style="font-size: 0.75rem; color: #10B981; font-weight: 600;">28.2% Net Margin</div>
            </div>
        </div>
        <div style="background: #EEF2FF; border: 1px dashed #A5B4FC; border-radius: 10px; padding: 1.25rem; text-align: center; color: #4338CA; font-weight: 500; font-size: 0.95rem;">
            📊 Interactive Visual Charts: Monthly Revenue Trend • Category Share • Regional Performance
        </div>
    </div>
    """, unsafe_allow_html=True)

    st.markdown("<div style='height: 3rem;'></div>", unsafe_allow_html=True)

    # How It Works (3 Steps)
    st.markdown("<h2 style='text-align: center; font-weight: 800; color: #0F172A; margin-bottom: 0.5rem;'>How It Works</h2>", unsafe_allow_html=True)
    st.markdown("<p style='text-align: center; color: #64748B; margin-bottom: 2rem;'>From spreadsheet to executive-ready dashboard in 3 simple steps.</p>", unsafe_allow_html=True)

    step1, step2, step3 = st.columns(3)
    with step1:
        st.markdown("""
        <div class="cf-card" style="text-align: center; height: 100%;">
            <div style="font-size: 2.5rem; margin-bottom: 0.5rem;">📥</div>
            <div style="font-size: 1.15rem; font-weight: 700; margin-bottom: 0.5rem; color: #1E293B;">1. Upload Your Data</div>
            <p style="color: #64748B; font-size: 0.9rem; line-height: 1.5;">
                Drag and drop your CSV or Excel spreadsheets. Fast, secure, and private.
            </p>
        </div>
        """, unsafe_allow_html=True)
    with step2:
        st.markdown("""
        <div class="cf-card" style="text-align: center; height: 100%;">
            <div style="font-size: 2.5rem; margin-bottom: 0.5rem;">💡</div>
            <div style="font-size: 1.15rem; font-weight: 700; margin-bottom: 0.5rem; color: #1E293B;">2. Discover Insights</div>
            <p style="color: #64748B; font-size: 0.9rem; line-height: 1.5;">
                Automatic data quality health checks, trend detection, and smart observations.
            </p>
        </div>
        """, unsafe_allow_html=True)
    with step3:
        st.markdown("""
        <div class="cf-card" style="text-align: center; height: 100%;">
            <div style="font-size: 2.5rem; margin-bottom: 0.5rem;">📊</div>
            <div style="font-size: 1.15rem; font-weight: 700; margin-bottom: 0.5rem; color: #1E293B;">3. Build Dashboards</div>
            <p style="color: #64748B; font-size: 0.9rem; line-height: 1.5;">
                Select columns, generate beautiful charts with one click, and export reports.
            </p>
        </div>
        """, unsafe_allow_html=True)

    st.markdown("<div style='height: 3rem;'></div>", unsafe_allow_html=True)

    # Feature Section (8 Features)
    st.markdown("<h2 style='text-align: center; font-weight: 800; color: #0F172A; margin-bottom: 0.5rem;'>Powerful Features Built for Clarity</h2>", unsafe_allow_html=True)
    st.markdown("<p style='text-align: center; color: #64748B; margin-bottom: 2rem;'>Everything you need to understand your numbers without engineering complexity.</p>", unsafe_allow_html=True)

    f_col1, f_col2, f_col3, f_col4 = st.columns(4)
    with f_col1:
        st.markdown("""
        <div class="cf-feat-card">
            <div class="cf-feat-icon">📁</div>
            <div class="cf-feat-title">Easy Spreadsheet Upload</div>
            <div class="cf-feat-desc">Upload CSV, XLSX, or XLS files seamlessly with automatic schema detection.</div>
        </div>
        """, unsafe_allow_html=True)
    with f_col2:
        st.markdown("""
        <div class="cf-feat-card">
            <div class="cf-feat-icon">✨</div>
            <div class="cf-feat-title">Automatic Data Insights</div>
            <div class="cf-feat-desc">Instant mathematical summaries revealing top drivers, outliers, and patterns.</div>
        </div>
        """, unsafe_allow_html=True)
    with f_col3:
        st.markdown("""
        <div class="cf-feat-card">
            <div class="cf-feat-icon">📈</div>
            <div class="cf-feat-title">Interactive Charts</div>
            <div class="cf-feat-desc">Dynamic bar, line, area, and donut charts with custom hover tooltips and filtering.</div>
        </div>
        """, unsafe_allow_html=True)
    with f_col4:
        st.markdown("""
        <div class="cf-feat-card">
            <div class="cf-feat-icon">🎯</div>
            <div class="cf-feat-title">Beautiful Dashboards</div>
            <div class="cf-feat-desc">Organize KPIs and visual charts into cohesive executive dashboards in minutes.</div>
        </div>
        """, unsafe_allow_html=True)

    st.markdown("<div style='height: 1rem;'></div>", unsafe_allow_html=True)

    f_col5, f_col6, f_col7, f_col8 = st.columns(4)
    with f_col5:
        st.markdown("""
        <div class="cf-feat-card">
            <div class="cf-feat-icon">🛡️</div>
            <div class="cf-feat-title">Data Quality Checks</div>
            <div class="cf-feat-desc">Visual scorecards highlighting missing fields, duplicates, and format inconsistencies.</div>
        </div>
        """, unsafe_allow_html=True)
    with f_col6:
        st.markdown("""
        <div class="cf-feat-card">
            <div class="cf-feat-icon">💾</div>
            <div class="cf-feat-title">Saved Reports</div>
            <div class="cf-feat-desc">Persist your custom visualizations and datasets safely across browser sessions.</div>
        </div>
        """, unsafe_allow_html=True)
    with f_col7:
        st.markdown("""
        <div class="cf-feat-card">
            <div class="cf-feat-icon">🔒</div>
            <div class="cf-feat-title">Secure Workspaces</div>
            <div class="cf-feat-desc">Complete multi-tenant isolation ensuring your business data remains strictly private.</div>
        </div>
        """, unsafe_allow_html=True)
    with f_col8:
        st.markdown("""
        <div class="cf-feat-card">
            <div class="cf-feat-icon">🚀</div>
            <div class="cf-feat-title">Easy Export</div>
            <div class="cf-feat-desc">Download clean datasets, print reports, and share key findings with your team.</div>
        </div>
        """, unsafe_allow_html=True)

    st.markdown("<div style='height: 3rem;'></div>", unsafe_allow_html=True)

    # Benefits Section
    st.markdown("<h2 style='text-align: center; font-weight: 800; color: #0F172A; margin-bottom: 0.5rem;'>Why Businesses Choose CommerceFlow</h2>", unsafe_allow_html=True)
    st.markdown("<p style='text-align: center; color: #64748B; margin-bottom: 2rem;'>Built specifically for operators, analysts, and founders who need quick clarity.</p>", unsafe_allow_html=True)

    b1, b2 = st.columns(2)
    with b1:
        st.markdown("""
        <div class="cf-card" style="height: 100%;">
            <div style="font-weight: 700; font-size: 1.1rem; color: #4F46E5; margin-bottom: 0.5rem;">⏱️ Save Hours Every Week</div>
            <p style="color: #475569; font-size: 0.95rem; line-height: 1.6;">
                Eliminate repetitive spreadsheet formulas and manual pivot tables. Upload your file once and get instant visual analytics.
            </p>
            <div style="font-weight: 700; font-size: 1.1rem; color: #4F46E5; margin-top: 1.5rem; margin-bottom: 0.5rem;">🔍 Understand Performance at a Glance</div>
            <p style="color: #475569; font-size: 0.95rem; line-height: 1.6;">
                Spot top-performing channels, regional differences, and margin changes before they impact your bottom line.
            </p>
        </div>
        """, unsafe_allow_html=True)
    with b2:
        st.markdown("""
        <div class="cf-card" style="height: 100%;">
            <div style="font-weight: 700; font-size: 1.1rem; color: #4F46E5; margin-bottom: 0.5rem;">🚫 No Code or Technical Setup</div>
            <p style="color: #475569; font-size: 0.95rem; line-height: 1.6;">
                No SQL required, no Python scripts to maintain, and no complex business intelligence server configuration.
            </p>
            <div style="font-weight: 700; font-size: 1.1rem; color: #4F46E5; margin-top: 1.5rem; margin-bottom: 0.5rem;">📄 Executive-Ready Reporting</div>
            <p style="color: #475569; font-size: 0.95rem; line-height: 1.6;">
                Present clean, professional charts and KPI summary cards that investors, partners, and stakeholders immediately respect.
            </p>
        </div>
        """, unsafe_allow_html=True)

    st.markdown("<div style='height: 3rem;'></div>", unsafe_allow_html=True)

    # Call to Action (CTA) Section
    st.markdown("""
    <div class="cf-hero" style="background: linear-gradient(135deg, #312E81 0%, #4F46E5 100%); color: #FFFFFF; text-align: center; padding: 3rem 2rem;">
        <h2 style="color: #FFFFFF; font-weight: 800; font-size: 2.2rem; margin-bottom: 0.75rem;">Ready to make sense of your data?</h2>
        <p style="color: #E0E7FF; font-size: 1.1rem; max-width: 600px; margin: 0 auto 1.75rem auto;">
            Join entrepreneurs, analysts, and operators using CommerceFlow to turn raw spreadsheets into clear business decisions.
        </p>
    </div>
    """, unsafe_allow_html=True)

    _, cta_c, _ = st.columns([2, 3, 2])
    with cta_c:
        if st.button("✨ Start Exploring Now", key="cta_explore_btn", use_container_width=True):
            on_get_started()

    # Footer
    st.markdown("""
    <div class="cf-footer">
        <div style="display: flex; justify-content: center; gap: 2rem; margin-bottom: 1rem; flex-wrap: wrap;">
            <a href="#" style="color: #64748B; text-decoration: none; font-weight: 500;">About</a>
            <a href="#" style="color: #64748B; text-decoration: none; font-weight: 500;">Features</a>
            <a href="#" style="color: #64748B; text-decoration: none; font-weight: 500;">Documentation</a>
            <a href="#" style="color: #64748B; text-decoration: none; font-weight: 500;">Contact</a>
            <a href="#" style="color: #64748B; text-decoration: none; font-weight: 500;">Privacy Policy (Draft)</a>
            <a href="#" style="color: #64748B; text-decoration: none; font-weight: 500;">Terms of Service (Draft)</a>
        </div>
        <div style="color: #94A3B8; font-size: 0.8rem;">
            CommerceFlow 3.0 • Self-Service Data Analytics & Visual Intelligence
        </div>
    </div>
    """, unsafe_allow_html=True)
