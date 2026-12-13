"""
Home page for Rathinam Campus Care.
Displays the Rathinam College logo banner, app-like icon tile grid,
live campus stats, category icon legend, sharing tools (link, WhatsApp, QR), and footer.
"""

import streamlit as st

from core.database import get_quick_stats, init_db
from core.theme import APP_BRANDING, CATEGORY_ICONS_SVG, THEME_COLORS
from core.utils import (
    get_logo_base64,
    render_footer,
    render_share_section,
    setup_page,
)

# Initialize database tables and seed sample data only if empty
init_db()

setup_page(
    APP_BRANDING["project_name"],
    "",
    show_banner=False,
)

# Branded Home Banner with Rathinam College logo, app name, and tagline
logo_b64 = get_logo_base64()
logo_html = (
    f'<div class="logo-surface" style="margin-bottom:0.8rem;">'
    f'<img src="data:image/png;base64,{logo_b64}" style="max-height:72px; width:auto;" alt="Rathinam College Logo"/>'
    f"</div>"
    if logo_b64
    else ""
)

st.markdown(
    f"""
    <div class="rathinam-banner">
        {logo_html}
        <h1>{APP_BRANDING['project_name']}</h1>
        <p><strong>{APP_BRANDING['tagline']}</strong> &nbsp;•&nbsp; Smart Campus Maintenance for {APP_BRANDING['college_name']}</p>
    </div>
    """,
    unsafe_allow_html=True,
)

st.markdown(
    '<div class="campus-instruction">'
    "Tap any tile below to report a campus issue (photo + English/Tamil/Tanglish), track your ticket, or view analytics."
    "</div>",
    unsafe_allow_html=True,
)

# Mobile-first app icon tile grid
st.subheader("Quick Actions")
tiles = [
    {
        "title": "Report Issue",
        "subtitle": "Photo or text",
        "emoji": "📝",
        "color": THEME_COLORS["primary"],
        "page": "pages/1_Submit_Complaint.py",
        "icon": ":material/add_circle:",
    },
    {
        "title": "Track Complaint",
        "subtitle": "Live timeline",
        "emoji": "🔍",
        "color": THEME_COLORS["secondary"],
        "page": "pages/2_Track_Complaint.py",
        "icon": ":material/search:",
    },
    {
        "title": "Staff Login",
        "subtitle": "Manage tickets",
        "emoji": "🛠️",
        "color": THEME_COLORS["accent"],
        "page": "pages/3_Staff_Dashboard.py",
        "icon": ":material/engineering:",
    },
    {
        "title": "Analytics",
        "subtitle": "Hotspots & AI",
        "emoji": "📊",
        "color": "#16A34A",
        "page": "pages/4_Analytics.py",
        "icon": ":material/bar_chart:",
    },
    {
        "title": "About",
        "subtitle": "Flow & AI info",
        "emoji": "ℹ️",
        "color": "#64748B",
        "page": "pages/5_About_and_AI_Declaration.py",
        "icon": ":material/info:",
    },
]

cols = st.columns(5)
for idx, tile in enumerate(tiles):
    with cols[idx]:
        st.markdown(
            f"""
            <div class="tile-card">
                <div class="tile-icon-circle" style="background-color:{tile['color']};">
                    {tile['emoji']}
                </div>
                <div style="font-weight:700; font-size:0.95rem;">{tile['title']}</div>
                <div style="font-size:0.78rem; opacity:0.75; margin-bottom:0.2rem;">{tile['subtitle']}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        st.page_link(tile["page"], label=f"Open", icon=tile["icon"], width="stretch")

st.divider()
st.subheader("Live Campus Snapshot")

stats = get_quick_stats()
if stats["total"] == 0:
    st.info("No complaints yet. Be the first to report an issue.")
else:
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Total Complaints", stats["total"])
    m2.metric("Open Issues", stats["open"])
    m3.metric("High Urgency Open", stats["high_open"])
    m4.metric("Fixed This Week", stats["fixed_this_week"])

# Consistent category icon legend
st.markdown(
    f"""
    <div class="app-card" style="margin-top:1rem;">
        <div class="app-card-title">Categories Handled Automatically by AI</div>
        <div style="display:flex; flex-wrap:wrap; gap:14px; font-size:0.92rem;">
            <span>{CATEGORY_ICONS_SVG['Damage']} <strong>Damage</strong> (broken/cracked)</span>
            <span>{CATEGORY_ICONS_SVG['Maintenance']} <strong>Maintenance</strong> (fans, taps, lights)</span>
            <span>{CATEGORY_ICONS_SVG['Cleaning']} <strong>Cleaning</strong> (dustbins, hygiene)</span>
            <span>{CATEGORY_ICONS_SVG['Development Request']} <strong>Development</strong> (new requests)</span>
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)

st.divider()
render_share_section()

st.info(
    "Demo tip: Try tracking sample ticket `CMP-0004` (Fixed, ready for student rating) "
    "or `CMP-0001` (High urgency electrical issue)."
)

render_footer()
