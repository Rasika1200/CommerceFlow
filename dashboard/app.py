"""
CommerceFlow 3.0: Complete Commercial SaaS Application.
"Your data. Beautifully understood."
Unified self-service analytics platform for spreadsheets and modern business data.
"""

import os
import sys

# Ensure repository root is on sys.path
ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

import streamlit as st

# Import Core SaaS Subsystems
from saas.auth import authenticate_user, register_user
from saas.workspace import create_workspace, get_user_workspaces
from saas.sample_data import load_sample_dataset_into_workspace

# Import UI Design System & Views
from dashboard.ui_styles import inject_custom_styles
from dashboard.landing import render_landing_page
from dashboard.auth_views import render_login_view, render_signup_view
from dashboard.pages_saas.home_view import render_home_view
from dashboard.pages_saas.upload_view import render_upload_view
from dashboard.pages_saas.my_data_view import render_my_data_view
from dashboard.pages_saas.chart_builder_view import render_chart_builder_view
from dashboard.pages_saas.dashboard_builder_view import render_dashboard_builder_view
from dashboard.pages_saas.insights_view import render_insights_view
from dashboard.pages_saas.activity_view import render_activity_view
from dashboard.pages_saas.settings_help_view import render_settings_view, render_help_view

# Streamlit Page Configuration
st.set_page_config(
    page_title="CommerceFlow 3.0 | Your Data. Beautifully Understood.",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Initialize Session State
if "authenticated" not in st.session_state:
    st.session_state["authenticated"] = False
if "is_demo_mode" not in st.session_state:
    st.session_state["is_demo_mode"] = False
if "user_info" not in st.session_state:
    st.session_state["user_info"] = None
if "active_workspace_id" not in st.session_state:
    st.session_state["active_workspace_id"] = None
if "auth_page_mode" not in st.session_state:
    st.session_state["auth_page_mode"] = "landing" # 'landing', 'login', 'signup'
if "nav_page" not in st.session_state:
    st.session_state["nav_page"] = "home"
if "dark_mode" not in st.session_state:
    st.session_state["dark_mode"] = False

# Inject SaaS Stylesheet
inject_custom_styles(dark_mode=st.session_state["dark_mode"])

# Navigation Routing Helper
def set_nav_page(page_name: str):
    st.session_state["nav_page"] = page_name
    st.rerun()

# Demo Mode Initializer
def launch_demo_mode():
    st.session_state["is_demo_mode"] = True
    st.session_state["authenticated"] = True
    demo_ws_id = "ws_demo_sandbox"
    st.session_state["active_workspace_id"] = demo_ws_id
    st.session_state["user_info"] = {
        "id": "demo_user",
        "email": "demo.guest@commerceflow.io",
        "full_name": "Demo Guest"
    }
    # Ensure sample retail dataset is loaded in demo workspace
    load_sample_dataset_into_workspace(demo_ws_id, "demo_user")
    st.session_state["nav_page"] = "home"
    st.rerun()

# Auth Success Handler
def on_auth_success(auth_res: dict):
    st.session_state["authenticated"] = True
    st.session_state["is_demo_mode"] = False
    st.session_state["active_workspace_id"] = auth_res["default_workspace_id"]
    st.session_state["user_info"] = {
        "id": auth_res["user_id"],
        "email": auth_res["email"],
        "full_name": auth_res.get("full_name") or auth_res["email"].split("@")[0].capitalize()
    }
    st.session_state["nav_page"] = "home"
    st.rerun()

# Sign Out Handler
def sign_out():
    st.session_state["authenticated"] = False
    st.session_state["is_demo_mode"] = False
    st.session_state["user_info"] = None
    st.session_state["active_workspace_id"] = None
    st.session_state["auth_page_mode"] = "landing"
    st.session_state["nav_page"] = "home"
    st.rerun()

# -------------------------------------------------------------
# UNAUTHENTICATED ROUTING: Landing Page, Login, Sign Up
# -------------------------------------------------------------
if not st.session_state["authenticated"]:
    # Collapse sidebar on public screens
    mode = st.session_state["auth_page_mode"]
    
    if mode == "login":
        render_login_view(
            on_success=on_auth_success,
            on_switch_to_signup=lambda: st.session_state.update({"auth_page_mode": "signup"}),
            on_back_to_landing=lambda: st.session_state.update({"auth_page_mode": "landing"}),
            on_try_demo=launch_demo_mode
        )
    elif mode == "signup":
        render_signup_view(
            on_success=on_auth_success,
            on_switch_to_login=lambda: st.session_state.update({"auth_page_mode": "login"}),
            on_back_to_landing=lambda: st.session_state.update({"auth_page_mode": "landing"}),
            on_try_demo=launch_demo_mode
        )
    else:
        render_landing_page(
            on_get_started=lambda: st.session_state.update({"auth_page_mode": "signup"}),
            on_try_demo=launch_demo_mode,
            on_sign_in=lambda: st.session_state.update({"auth_page_mode": "login"})
        )

# -------------------------------------------------------------
# AUTHENTICATED ROUTING: Unified CommerceFlow 3.0 SaaS Portal
# -------------------------------------------------------------
else:
    user_info = st.session_state["user_info"]
    active_ws_id = st.session_state["active_workspace_id"]

    # Demo Mode Warning Banner
    if st.session_state.get("is_demo_mode", False):
        st.markdown("""
        <div class="cf-demo-banner">
            <div>✨ <b>Demo Sandbox Mode:</b> You are exploring preloaded retail data. Changes are temporary.</div>
        </div>
        """, unsafe_allow_html=True)
        col_dm1, col_dm2 = st.columns([4, 1])
        with col_dm2:
            if st.button("🚀 Create Free Account", key="demo_convert_btn"):
                st.session_state["authenticated"] = False
                st.session_state["is_demo_mode"] = False
                st.session_state["auth_page_mode"] = "signup"
                st.rerun()

    # SIDEBAR: Commercial Simplified Navigation
    st.sidebar.markdown("""
    <div style="display: flex; align-items: center; gap: 0.6rem; margin-bottom: 1.5rem; padding: 0.5rem 0;">
        <span style="font-size: 1.8rem;">⚡</span>
        <div>
            <div style="font-size: 1.25rem; font-weight: 800; letter-spacing: -0.02em; color: #4F46E5;">CommerceFlow</div>
            <div style="font-size: 0.72rem; color: #64748B; font-weight: 500;">Your data. Beautifully understood.</div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    nav_options = {
        "home": "🏠 Home",
        "my_data": "📁 My Data",
        "upload": "📥 Upload Data",
        "chart_builder": "📈 Chart Builder",
        "dashboards": "📊 Dashboards",
        "insights": "💡 Insights",
        "activity": "⚡ Activity"
    }

    current_nav = st.session_state.get("nav_page", "home")
    if current_nav not in nav_options:
        current_nav = "home"

    selected_nav_label = st.sidebar.radio(
        "Navigation",
        options=list(nav_options.values()),
        index=list(nav_options.keys()).index(current_nav),
        label_visibility="collapsed"
    )

    # Invert mapping
    new_nav_key = next(k for k, v in nav_options.items() if v == selected_nav_label)
    if new_nav_key != current_nav:
        st.session_state["nav_page"] = new_nav_key
        st.rerun()

    st.sidebar.markdown("---")

    # Secondary Navigation: Settings & Help
    col_s1, col_s2 = st.sidebar.columns(2)
    with col_s1:
        if st.button("⚙️ Settings", use_container_width=True):
            set_nav_page("settings")
    with col_s2:
        if st.button("❓ Help", use_container_width=True):
            set_nav_page("help")

    st.sidebar.markdown("---")

    # Workspace Management in Sidebar
    if not st.session_state.get("is_demo_mode", False):
        user_workspaces = get_user_workspaces(user_info["id"])
        ws_map = {w["name"]: w["id"] for w in user_workspaces}
        if ws_map:
            current_ws_name = next((k for k, v in ws_map.items() if v == active_ws_id), list(ws_map.keys())[0])
            chosen_ws = st.sidebar.selectbox("Active Workspace", list(ws_map.keys()), index=list(ws_map.keys()).index(current_ws_name))
            if ws_map[chosen_ws] != active_ws_id:
                st.session_state["active_workspace_id"] = ws_map[chosen_ws]
                st.rerun()

        with st.sidebar.expander("➕ New Workspace"):
            new_ws_input = st.text_input("Workspace Name", placeholder="e.g. Marketing Team")
            if st.button("Create Workspace"):
                if new_ws_input.strip():
                    created = create_workspace(new_ws_input.strip(), user_info["id"])
                    st.session_state["active_workspace_id"] = created["workspace_id"]
                    st.success("Workspace created!")
                    st.rerun()

    # User Profile & Sign Out
    st.sidebar.markdown(f"""
    <div style="background: rgba(79, 70, 229, 0.05); border: 1px solid rgba(79, 70, 229, 0.15); border-radius: 8px; padding: 0.75rem; margin-top: 1rem; margin-bottom: 0.5rem;">
        <div style="font-weight: 700; font-size: 0.88rem; color: #0F172A;">{user_info.get('full_name', 'User')}</div>
        <div style="color: #64748B; font-size: 0.78rem;">{user_info.get('email', '')}</div>
    </div>
    """, unsafe_allow_html=True)

    if st.sidebar.button("🚪 Sign Out", use_container_width=True):
        sign_out()

    # MAIN CONTENT ROUTING
    page = st.session_state["nav_page"]

    if page == "home":
        render_home_view(user_info, active_ws_id, set_nav_page)
    elif page == "upload":
        render_upload_view(active_ws_id, user_info["id"], set_nav_page)
    elif page == "my_data":
        render_my_data_view(active_ws_id, user_info["id"], set_nav_page)
    elif page == "chart_builder":
        render_chart_builder_view(active_ws_id, user_info["id"], set_nav_page)
    elif page == "dashboards":
        render_dashboard_builder_view(active_ws_id, user_info["id"], set_nav_page)
    elif page == "insights":
        render_insights_view(active_ws_id, user_info["id"], set_nav_page)
    elif page == "activity":
        render_activity_view(active_ws_id, user_info["id"])
    elif page == "settings":
        render_settings_view(user_info, active_ws_id, lambda mode: st.session_state.update({"dark_mode": mode}))
    elif page == "help":
        render_help_view()
    else:
        render_home_view(user_info, active_ws_id, set_nav_page)
