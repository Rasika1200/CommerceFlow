"""
CommerceFlow 3.0 Commercial SaaS Design System & CSS Styling.
Modern, minimal, premium SaaS aesthetic:
- Primary: Indigo (#4F46E5)
- Secondary: Soft Purple (#8B5CF6)
- Background: Light Slate (#F8FAFC) / Dark Slate (#0F172A)
- Card: Clean White / Dark Glass with subtle drop shadows
- Typography: Inter with high contrast hierarchy
"""

import streamlit as st

def inject_custom_styles(dark_mode: bool = False):
    """Injects commercial-grade SaaS styling into Streamlit DOM."""
    
    bg_app = "#0B0F19" if dark_mode else "#F8FAFC"
    bg_card = "#1E293B" if dark_mode else "#FFFFFF"
    text_main = "#F8FAFC" if dark_mode else "#0F172A"
    text_muted = "#94A3B8" if dark_mode else "#64748B"
    border_color = "rgba(255, 255, 255, 0.08)" if dark_mode else "#E2E8F0"
    card_shadow = "0 10px 25px -5px rgba(0, 0, 0, 0.4)" if dark_mode else "0 4px 12px -2px rgba(0, 0, 0, 0.05), 0 2px 6px -1px rgba(0, 0, 0, 0.03)"
    stat_bg = "#192231" if dark_mode else "#F1F5F9"

    css = f"""
    <style>
        @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800&display=swap');

        /* Root App Layout */
        .stApp {{
            background-color: {bg_app} !important;
            color: {text_main} !important;
            font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif !important;
        }}

        /* Clean Sidebar Styling */
        section[data-testid="stSidebar"] {{
            background-color: {"#0F172A" if dark_mode else "#FFFFFF"} !important;
            border-right: 1px solid {border_color} !important;
            box-shadow: 2px 0 8px rgba(0, 0, 0, 0.02);
        }}

        section[data-testid="stSidebar"] h1, 
        section[data-testid="stSidebar"] h2, 
        section[data-testid="stSidebar"] h3 {{
            color: {text_main} !important;
            font-weight: 700;
        }}

        /* Hide default Streamlit header & footer */
        #MainMenu, header, footer {{
            visibility: hidden;
        }}

        /* Buttons */
        .stButton > button {{
            background: linear-gradient(135deg, #4F46E5 0%, #6366F1 100%) !important;
            color: #FFFFFF !important;
            border: none !important;
            border-radius: 8px !important;
            padding: 0.55rem 1.25rem !important;
            font-weight: 600 !important;
            font-size: 0.95rem !important;
            letter-spacing: -0.01em !important;
            transition: all 0.2s ease-in-out !important;
            box-shadow: 0 4px 12px rgba(79, 70, 229, 0.25) !important;
        }}

        .stButton > button:hover {{
            background: linear-gradient(135deg, #4338CA 0%, #4F46E5 100%) !important;
            transform: translateY(-1px) !important;
            box-shadow: 0 6px 16px rgba(79, 70, 229, 0.35) !important;
        }}

        /* Secondary / Outlined Button Style for Cancel/Back */
        .cf-btn-secondary button {{
            background: {"#1E293B" if dark_mode else "#FFFFFF"} !important;
            color: {text_main} !important;
            border: 1px solid {border_color} !important;
            box-shadow: none !important;
        }}

        .cf-btn-secondary button:hover {{
            background: {"#334155" if dark_mode else "#F1F5F9"} !important;
            border-color: #CBD5E1 !important;
        }}

        /* Hero Container */
        .cf-hero {{
            background: {"linear-gradient(135deg, #1E1B4B 0%, #0F172A 100%)" if dark_mode else "linear-gradient(135deg, #EEF2FF 0%, #FAF5FF 50%, #F8FAFC 100%)"};
            border: 1px solid {border_color};
            border-radius: 16px;
            padding: 2.75rem 2.25rem;
            margin-bottom: 2rem;
            box-shadow: {card_shadow};
            text-align: center;
        }}

        .cf-hero-title {{
            font-size: 2.5rem;
            font-weight: 800;
            letter-spacing: -0.03em;
            line-height: 1.15;
            background: linear-gradient(135deg, #4F46E5 0%, #7C3AED 50%, #9333EA 100%);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
            margin-bottom: 0.85rem;
        }}

        .cf-hero-sub {{
            font-size: 1.15rem;
            color: {text_muted};
            max-width: 650px;
            margin: 0 auto 1.5rem auto;
            line-height: 1.6;
        }}

        /* SaaS Card */
        .cf-card {{
            background-color: {bg_card};
            border: 1px solid {border_color};
            border-radius: 12px;
            padding: 1.5rem;
            margin-bottom: 1.25rem;
            box-shadow: {card_shadow};
            transition: transform 0.15s ease, box-shadow 0.15s ease;
        }}

        .cf-card:hover {{
            box-shadow: 0 10px 20px -3px rgba(0, 0, 0, 0.08);
        }}

        /* Metric / Summary Cards */
        .cf-metric-card {{
            background: {bg_card};
            border: 1px solid {border_color};
            border-radius: 12px;
            padding: 1.25rem 1.5rem;
            box-shadow: {card_shadow};
            display: flex;
            flex-direction: column;
            justify-content: space-between;
        }}

        .cf-metric-label {{
            font-size: 0.85rem;
            font-weight: 600;
            text-transform: uppercase;
            letter-spacing: 0.05em;
            color: {text_muted};
            margin-bottom: 0.35rem;
        }}

        .cf-metric-val {{
            font-size: 1.9rem;
            font-weight: 800;
            color: {text_main};
            letter-spacing: -0.02em;
        }}

        .cf-metric-hint {{
            font-size: 0.8rem;
            color: #10B981;
            font-weight: 500;
            margin-top: 0.25rem;
        }}

        /* Badges */
        .cf-badge {{
            display: inline-block;
            padding: 0.25rem 0.65rem;
            border-radius: 9999px;
            font-size: 0.75rem;
            font-weight: 600;
            text-transform: uppercase;
            letter-spacing: 0.04em;
        }}

        .cf-badge-success {{
            background: rgba(16, 185, 129, 0.12);
            color: #059669;
            border: 1px solid rgba(16, 185, 129, 0.3);
        }}

        .cf-badge-info {{
            background: rgba(79, 70, 229, 0.12);
            color: #4F46E5;
            border: 1px solid rgba(79, 70, 229, 0.3);
        }}

        .cf-badge-warning {{
            background: rgba(245, 158, 11, 0.12);
            color: #D97706;
            border: 1px solid rgba(245, 158, 11, 0.3);
        }}

        /* Guided Step Pill */
        .cf-step-pill {{
            display: inline-flex;
            align-items: center;
            gap: 0.5rem;
            padding: 0.4rem 0.85rem;
            border-radius: 8px;
            font-size: 0.85rem;
            font-weight: 600;
            background: {stat_bg};
            color: {text_main};
            border: 1px solid {border_color};
            margin-right: 0.5rem;
        }}

        .cf-step-active {{
            background: #4F46E5 !important;
            color: #FFFFFF !important;
            border-color: #4F46E5 !important;
        }}

        /* Demo Mode Banner */
        .cf-demo-banner {{
            background: linear-gradient(90deg, #4338CA 0%, #6D28D9 100%);
            color: #FFFFFF;
            padding: 0.6rem 1.25rem;
            border-radius: 8px;
            font-size: 0.88rem;
            font-weight: 500;
            display: flex;
            justify-content: space-between;
            align-items: center;
            margin-bottom: 1.25rem;
            box-shadow: 0 4px 12px rgba(67, 56, 202, 0.25);
        }}

        /* Quality Score Circle */
        .cf-score-box {{
            text-align: center;
            padding: 1.25rem;
            border-radius: 12px;
            background: {stat_bg};
            border: 1px solid {border_color};
        }}

        .cf-score-number {{
            font-size: 2.4rem;
            font-weight: 800;
            color: #4F46E5;
            line-height: 1;
        }}

        .cf-score-label {{
            font-size: 0.85rem;
            font-weight: 600;
            color: {text_muted};
            margin-top: 0.35rem;
        }}

        /* Modern Feature Card */
        .cf-feat-card {{
            background: {bg_card};
            border: 1px solid {border_color};
            border-radius: 12px;
            padding: 1.5rem;
            height: 100%;
            box-shadow: {card_shadow};
            display: flex;
            flex-direction: column;
            gap: 0.5rem;
        }}

        .cf-feat-icon {{
            font-size: 1.75rem;
            margin-bottom: 0.25rem;
        }}

        .cf-feat-title {{
            font-size: 1.05rem;
            font-weight: 700;
            color: {text_main};
        }}

        .cf-feat-desc {{
            font-size: 0.88rem;
            color: {text_muted};
            line-height: 1.5;
        }}

        /* Footer */
        .cf-footer {{
            border-top: 1px solid {border_color};
            padding: 2.5rem 0 1.5rem 0;
            margin-top: 3.5rem;
            color: {text_muted};
            font-size: 0.85rem;
            text-align: center;
        }}
    </style>
    """
    st.markdown(css, unsafe_allow_html=True)
