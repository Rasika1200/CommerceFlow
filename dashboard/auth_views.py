"""
Dedicated Login and Signup Views for CommerceFlow 3.0.
Full-screen card layout with input validation, helpful feedback,
secure authentication, and zero-sidebar clutter.
"""

import streamlit as st
import re
from saas.auth import authenticate_user, register_user

def is_valid_email(email: str) -> bool:
    """Basic email format validator."""
    pattern = r"^[\w\.-]+@[\w\.-]+\.\w+$"
    return bool(re.match(pattern, email.strip()))

def render_login_view(on_success, on_switch_to_signup, on_back_to_landing, on_try_demo):
    """Renders the dedicated Commercial Login screen."""
    
    col_l, col_center, col_r = st.columns([1, 2, 1])
    
    with col_center:
        # Back Link
        if st.button("← Back to Overview", key="back_from_login"):
            on_back_to_landing()

        st.markdown("""
        <div class="cf-card" style="margin-top: 1rem; padding: 2.25rem;">
            <div style="text-align: center; margin-bottom: 1.5rem;">
                <div style="font-size: 2.5rem; line-height: 1; margin-bottom: 0.5rem;">⚡</div>
                <div style="font-size: 1.6rem; font-weight: 800; color: #0F172A; letter-spacing: -0.02em;">Welcome Back</div>
                <p style="color: #64748B; font-size: 0.95rem; margin-top: 0.25rem;">Sign in to your CommerceFlow workspace</p>
            </div>
        """, unsafe_allow_html=True)

        with st.form("login_form"):
            email = st.text_input("Work Email", placeholder="alex@company.com")
            password = st.text_input("Password", type="password", placeholder="Enter your password")
            submit = st.form_submit_button("Sign In to CommerceFlow", use_container_width=True)

            if submit:
                if not email or not password:
                    st.error("Please provide both email and password.")
                elif not is_valid_email(email):
                    st.error("Please enter a valid email address.")
                else:
                    try:
                        with st.spinner("Authenticating credentials..."):
                            res = authenticate_user(email, password)
                            on_success(res)
                    except Exception as e:
                        st.error(f"Authentication failed: {str(e)}")

        st.markdown("""</div>""", unsafe_allow_html=True)

        # Footnote links
        st.markdown("<div style='text-align: center; margin-top: 1.5rem;'>", unsafe_allow_html=True)
        c1, c2 = st.columns(2)
        with c1:
            st.markdown("Don't have an account?")
            if st.button("Create an Account", key="login_switch_signup_btn"):
                on_switch_to_signup()
        with c2:
            st.markdown("Want a quick look?")
            if st.button("✨ Launch Demo Mode", key="login_demo_btn"):
                on_try_demo()
        st.markdown("</div>", unsafe_allow_html=True)


def render_signup_view(on_success, on_switch_to_login, on_back_to_landing, on_try_demo):
    """Renders the dedicated Commercial Sign Up screen."""
    
    col_l, col_center, col_r = st.columns([1, 2, 1])
    
    with col_center:
        # Back Link
        if st.button("← Back to Overview", key="back_from_signup"):
            on_back_to_landing()

        st.markdown("""
        <div class="cf-card" style="margin-top: 1rem; padding: 2.25rem;">
            <div style="text-align: center; margin-bottom: 1.5rem;">
                <div style="font-size: 2.5rem; line-height: 1; margin-bottom: 0.5rem;">⚡</div>
                <div style="font-size: 1.6rem; font-weight: 800; color: #0F172A; letter-spacing: -0.02em;">Create Your Account</div>
                <p style="color: #64748B; font-size: 0.95rem; margin-top: 0.25rem;">Get started with self-service visual analytics</p>
            </div>
        """, unsafe_allow_html=True)

        with st.form("signup_form"):
            name = st.text_input("Full Name", placeholder="Alex Rivera")
            email = st.text_input("Work Email", placeholder="alex@company.com")
            password = st.text_input("Password", type="password", placeholder="At least 8 characters")
            confirm_pwd = st.text_input("Confirm Password", type="password", placeholder="Re-enter password")
            submit = st.form_submit_button("Create Free Workspace", use_container_width=True)

            if submit:
                if not name.strip():
                    st.error("Please enter your name.")
                elif not email or not is_valid_email(email):
                    st.error("Please provide a valid email address.")
                elif len(password) < 8:
                    st.error("Password must be at least 8 characters long.")
                elif password != confirm_pwd:
                    st.error("Passwords do not match. Please verify and retry.")
                else:
                    try:
                        with st.spinner("Creating your isolated workspace..."):
                            res = register_user(email, password, name)
                            on_success(res)
                    except Exception as e:
                        st.error(f"Sign up error: {str(e)}")

        st.markdown("""</div>""", unsafe_allow_html=True)

        # Footnote links
        st.markdown("<div style='text-align: center; margin-top: 1.5rem;'>", unsafe_allow_html=True)
        c1, c2 = st.columns(2)
        with c1:
            st.markdown("Already have an account?")
            if st.button("Sign In Here", key="signup_switch_login_btn"):
                on_switch_to_login()
        with c2:
            st.markdown("Explore without signing up:")
            if st.button("✨ Launch Demo Mode", key="signup_demo_btn"):
                on_try_demo()
        st.markdown("</div>", unsafe_allow_html=True)
