"""
User-Friendly Activity & Audit Feed for CommerceFlow 3.0.
Displays human-readable event history (Uploads, Quality Checks, Dashboard Creations)
with clear status badges and zero developer jargon.
"""

import streamlit as st
from saas.db import get_workspace_activities

def format_relative_time(iso_str: str) -> str:
    """Calculates human-readable relative timestamp."""
    from datetime import datetime, timezone
    try:
        dt = datetime.fromisoformat(iso_str.replace("Z", "+00:00"))
        now = datetime.now(timezone.utc)
        diff = now - dt
        seconds = int(diff.total_seconds())
        if seconds < 60:
            return "Just now"
        elif seconds < 3600:
            mins = seconds // 60
            return f"{mins} minute{'s' if mins != 1 else ''} ago"
        elif seconds < 86400:
            hrs = seconds // 3600
            return f"{hrs} hour{'s' if hrs != 1 else ''} ago"
        else:
            days = seconds // 86400
            return f"{days} day{'s' if days != 1 else ''} ago"
    except Exception:
        return iso_str[:16].replace("T", " ")

def render_activity_view(workspace_id: str, user_id: str):
    """Renders the friendly Activity page."""
    
    st.markdown("""
    <div style="margin-bottom: 1.5rem;">
        <h1 style="font-size: 2rem; font-weight: 800; color: #0F172A; letter-spacing: -0.02em; margin-bottom: 0.25rem;">
            Activity & History
        </h1>
        <p style="color: #64748B; font-size: 1rem; margin-top: 0;">
            Track dataset processing, quality verifications, and dashboard updates in your workspace.
        </p>
    </div>
    """, unsafe_allow_html=True)

    activities = get_workspace_activities(workspace_id, limit=50)

    if not activities:
        st.markdown("""
        <div class="cf-card" style="text-align: center; padding: 2.5rem;">
            <div style="font-size: 2.5rem; margin-bottom: 0.5rem;">⚡</div>
            <div style="font-size: 1.25rem; font-weight: 700; color: #0F172A;">No Activity Recorded Yet</div>
            <p style="color: #64748B; font-size: 0.95rem; margin-top: 0.25rem;">
                When you upload spreadsheets or generate dashboards, your workspace activity will appear here.
            </p>
        </div>
        """, unsafe_allow_html=True)
        return

    st.markdown(f"<div style='color: #64748B; font-size: 0.85rem; margin-bottom: 1rem;'>Showing {len(activities)} recent event(s)</div>", unsafe_allow_html=True)

    for act in activities:
        status = act.get("status", "Completed")
        if status == "Completed":
            badge_class = "cf-badge-success"
            badge_icon = "✓"
        elif status == "Processing":
            badge_class = "cf-badge-info"
            badge_icon = "⏳"
        elif status == "Needs Attention":
            badge_class = "cf-badge-warning"
            badge_icon = "⚠️"
        else:
            badge_class = "cf-badge-warning"
            badge_icon = "✕"

        rel_time = format_relative_time(act["created_at"])

        # Determine friendly icon based on action
        action_name = act.get("action", "Event")
        icon = "📁" if "Dataset" in action_name or "Spreadsheet" in action_name else (
            "📊" if "Dashboard" in action_name else (
                "📈" if "Chart" in action_name else "✨"
            )
        )

        st.markdown(f"""
        <div class="cf-card" style="padding: 1.15rem 1.35rem; margin-bottom: 0.85rem;">
            <div style="display: flex; justify-content: space-between; align-items: flex-start;">
                <div style="display: flex; align-items: flex-start; gap: 0.85rem;">
                    <div style="font-size: 1.5rem; line-height: 1;">{icon}</div>
                    <div>
                        <div style="font-weight: 700; color: #0F172A; font-size: 1.05rem;">{action_name}</div>
                        <div style="color: #475569; font-size: 0.9rem; margin-top: 0.2rem;">
                            {act.get('description', '')}
                        </div>
                    </div>
                </div>
                <div style="text-align: right;">
                    <span class="cf-badge {badge_class}">{badge_icon} {status}</span>
                    <div style="color: #94A3B8; font-size: 0.8rem; margin-top: 0.35rem;">{rel_time}</div>
                </div>
            </div>
        </div>
        """, unsafe_allow_html=True)
