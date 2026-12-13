"""
Theme, branding, icon, and secret-reading configuration for Rathinam Campus Care.
Edit the constants at the top of this file to update branding or colors app-wide.
"""

import os
from dotenv import load_dotenv
import streamlit as st

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# ---------------------------------------------------------------------------
# BRANDING CONFIGURATION (single place to update college/project names)
# ---------------------------------------------------------------------------
APP_BRANDING = {
    "college_name": "Rathinam College",
    "project_name": "Rathinam Campus Care",
    "tagline": "Report. Track. Resolve.",
    "footer": "Rathinam College | Student Project by Mukesh, B.E. CSE (AIML)",
    "logo_path": os.path.join(BASE_DIR, "assets", "rathinam_logo.png"),
}

# Dominant colors extracted directly from assets/rathinam_logo.png
THEME_COLORS = {
    "primary": "#9E1B9B",    # Rathinam Purple / Magenta
    "secondary": "#118CD1",  # Rathinam Blue
    "accent": "#F07822",     # Rathinam Orange
    "success": "#16A34A",
    "warning": "#EA580C",
    "danger": "#DC2626",
}

# Consistent SVG icons (Bootstrap-style) for categories:
# Damage (wrench), Maintenance (tools), Cleaning (broom), Development (lightbulb)
CATEGORY_ICONS_SVG = {
    "Damage": (
        '<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" fill="currentColor" '
        'viewBox="0 0 16 16" style="vertical-align:-2px;">'
        '<path d="M.102 2.223A3.004 3.004 0 0 0 3.78 5.897l6.341 6.252A3.003 3.003 0 0 0 13 16'
        'a3 3 0 1 0-.851-5.878L5.897 3.781A3.004 3.004 0 0 0 2.223.1l2.141 2.142L4 4l-1.757.364z"/></svg>'
    ),
    "Maintenance": (
        '<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" fill="currentColor" '
        'viewBox="0 0 16 16" style="vertical-align:-2px;">'
        '<path d="M1 0 0 1l2.2 3.081a1 1 0 0 0 .815.419h.07a1 1 0 0 1 .708.293l2.675 2.675-2.617 '
        '2.654A3.003 3.003 0 0 0 0 13a3 3 0 1 0 5.878-.851l2.654-2.617.968.968-.305.914a1 1 0 0 0 '
        '.242 1.023l3.27 3.27a.997.997 0 0 0 1.414 0l1.586-1.586a.997.997 0 0 0 0-1.414l-3.27-3.27'
        'a1 1 0 0 0-1.023-.242L10.5 9.5l-.96-.96 2.68-2.643A3.005 3.005 0 0 0 16 3q0-.405-.102-.777'
        'l-2.14 2.141L12 4l-.364-1.757L13.777.102a3 3 0 0 0-3.675 3.68L7.462 6.46 4.793 3.793a1 1 '
        '0 0 1-.293-.707v-.071a1 1 0 0 0-.419-.814zm9.646 10.646a.5.5 0 0 1 .708 0l2.914 2.915a.5.5 '
        '0 0 1-.707.707l-2.915-2.914a.5.5 0 0 1 0-.708"/></svg>'
    ),
    "Cleaning": (
        '<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" fill="currentColor" '
        'viewBox="0 0 16 16" style="vertical-align:-2px;">'
        '<path d="M15.225.775a.75.75 0 0 1 0 1.06l-5.74 5.74 1.65 1.65a.75.75 0 0 1 .09.95l-3.9 5.2'
        'a.75.75 0 0 1-1.13.08L.85 10.1a.75.75 0 0 1 .08-1.13l5.2-3.9a.75.75 0 0 1 .95.09l1.65 1.65'
        ' 5.74-5.74a.75.75 0 0 1 1.06 0zM6.4 6.67 2.47 9.62l3.91 3.91 2.95-3.93z"/></svg>'
    ),
    "Development Request": (
        '<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" fill="currentColor" '
        'viewBox="0 0 16 16" style="vertical-align:-2px;">'
        '<path d="M2 6a6 6 0 1 1 10.174 4.31c-.203.196-.359.4-.453.619l-.762 1.769A.5.5 0 0 1 10.5 13'
        'a.5.5 0 0 1 0 1 .5.5 0 0 1 0 1l-.224.447a1 1 0 0 1-.894.553H6.618a1 1 0 0 1-.894-.553L5.5 '
        '15a.5.5 0 0 1 0-1 .5.5 0 0 1 0-1 .5.5 0 0 1-.46-.302l-.761-1.77a2 2 0 0 0-.453-.618A5.98 '
        '5.98 0 0 1 2 6m6-5a5 5 0 0 0-3.479 8.592c.263.254.514.564.676.941L5.83 12h4.342l.632-1.467'
        'c.162-.377.413-.687.676-.941A5 5 0 0 0 8 1"/></svg>'
    ),
    "Needs Review": (
        '<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" fill="currentColor" '
        'viewBox="0 0 16 16" style="vertical-align:-2px;">'
        '<path d="M8 15A7 7 0 1 1 8 1a7 7 0 0 1 0 14m0 1A8 8 0 1 0 8 0a8 8 0 0 0 0 16"/>'
        '<path d="M5.255 5.786a.237.237 0 0 0 .241.247h.825c.138 0 .248-.113.266-.25.09-.656.54-1.134 '
        '1.342-1.134.686 0 1.314.343 1.314 1.168 0 .635-.374.927-.965 1.371-.673.489-1.206 1.06-1.168 '
        '1.987l.003.217a.25.25 0 0 0 .25.246h.811a.25.25 0 0 0 .25-.25v-.105c0-.718.273-.927 '
        '1.01-1.486.609-.463 1.244-.977 1.244-2.056 0-1.511-1.276-2.241-2.673-2.241-1.267 '
        '0-2.655.59-2.75 2.286m1.557 5.763c0 .533.425.927 1.01.927.609 0 1.028-.394 1.028-.927 '
        '0-.552-.42-.94-1.029-.94-.584 0-1.009.388-1.009.94"/></svg>'
    ),
}

# Material icon names for Streamlit native navigation widgets
CATEGORY_MATERIAL_ICONS = {
    "Damage": ":material/build:",
    "Maintenance": ":material/handyman:",
    "Cleaning": ":material/cleaning_services:",
    "Development Request": ":material/lightbulb:",
    "Needs Review": ":material/help:",
}

# Status workflow steps and colors/icons
STATUS_STEPS = ["Received", "Assigned", "In Progress", "Fixed"]

STATUS_STYLE = {
    "Received": {"color": "#118CD1", "bg": "#E0F2FE", "icon": "📥"},
    "Assigned": {"color": "#9E1B9B", "bg": "#F5E6F5", "icon": "👤"},
    "In Progress": {"color": "#F07822", "bg": "#FFEDD5", "icon": "⚙️"},
    "Fixed": {"color": "#15803D", "bg": "#DCFCE7", "icon": "✅"},
    "Rejected": {"color": "#64748B", "bg": "#F1F5F9", "icon": "⛔"},
}


def load_environment():
    """Load local .env file if present (never overrides Streamlit Cloud secrets)."""
    env_path = os.path.join(BASE_DIR, ".env")
    load_dotenv(dotenv_path=env_path)


def get_secret(key, default=""):
    """Read a secret from st.secrets when deployed, falling back to .env / environment variables."""
    load_environment()
    try:
        if key in st.secrets:
            val = st.secrets[key]
            if val is not None and str(val).strip() != "":
                return str(val).strip()
    except Exception:
        # st.secrets raises if no secrets.toml exists locally; fall back to env vars
        pass
    env_val = os.getenv(key, default)
    return str(env_val).strip() if env_val is not None else default
