"""
Utility helpers for Rathinam Campus Care.
Handles CSS loading, logo rendering, app-style cards and progress bars,
QR code and WhatsApp sharing, image validation, and rate limiting.
"""

import base64
import io
import os
import re
import time
import urllib.parse
import uuid
from datetime import datetime

from PIL import Image
import qrcode
import streamlit as st

from core.theme import (
    APP_BRANDING,
    CATEGORY_ICONS_SVG,
    STATUS_STEPS,
    STATUS_STYLE,
    get_secret,
    load_environment,
)

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UPLOADS_DIR = os.path.join(BASE_DIR, "uploads")
CSS_PATH = os.path.join(BASE_DIR, "assets", "style.css")

MAX_IMAGE_BYTES = 5 * 1024 * 1024  # 5 MB
ALLOWED_IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png"}
ALLOWED_MIME_TYPES = {"image/jpeg", "image/png"}
MAX_SUBMISSIONS_PER_HOUR = 5


def sanitize_text(text):
    """Clean user input by trimming extra spaces and removing control characters."""
    if not text:
        return ""
    cleaned = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", "", str(text))
    return cleaned.strip()


def validate_uploaded_image(uploaded_file):
    """
    Validate an uploaded image file for type (JPG/PNG), size (<= 5 MB), and image integrity.
    Returns (is_valid, error_message, image_bytes, extension).
    """
    if uploaded_file is None:
        return True, "", None, ""

    filename = uploaded_file.name or ""
    _, ext = os.path.splitext(filename.lower())
    if ext not in ALLOWED_IMAGE_EXTENSIONS:
        return False, "Only JPG and PNG images are allowed.", None, ""

    if getattr(uploaded_file, "type", "") and uploaded_file.type not in ALLOWED_MIME_TYPES:
        return False, "Invalid image file type. Please upload a JPG or PNG file.", None, ""

    image_bytes = uploaded_file.getvalue()
    if len(image_bytes) > MAX_IMAGE_BYTES:
        return False, "Image is larger than 5 MB. Please upload a smaller photo.", None, ""

    if len(image_bytes) == 0:
        return False, "Uploaded image file is empty.", None, ""

    try:
        img = Image.open(io.BytesIO(image_bytes))
        img.verify()
    except Exception:
        return False, "The uploaded file could not be read as a valid JPG or PNG image.", None, ""

    return True, "", image_bytes, ext


def save_uploaded_image_local(image_bytes, file_ext):
    """Save validated image bytes to local uploads/ folder using a random UUID filename."""
    if not image_bytes:
        return ""
    os.makedirs(UPLOADS_DIR, exist_ok=True)
    safe_name = f"{uuid.uuid4().hex}{file_ext}"
    full_path = os.path.join(UPLOADS_DIR, safe_name)
    with open(full_path, "wb") as f:
        f.write(image_bytes)
    return os.path.join("uploads", safe_name)


def get_display_image_source(image_path):
    """Return a URL directly if stored in Supabase Storage, or an absolute local file path."""
    if not image_path:
        return ""
    if str(image_path).startswith(("http://", "https://")):
        return image_path
    if os.path.isabs(image_path):
        return image_path
    return os.path.join(BASE_DIR, image_path)


def format_timestamp(iso_str):
    """Format an ISO timestamp string into a friendly date and time for display."""
    if not iso_str:
        return "-"
    try:
        dt = datetime.fromisoformat(str(iso_str))
        return dt.strftime("%d %b %Y, %I:%M %p")
    except ValueError:
        return str(iso_str)


def get_logo_image():
    """Load the Rathinam College logo image from assets/rathinam_logo.png."""
    logo_path = APP_BRANDING["logo_path"]
    if os.path.exists(logo_path):
        return Image.open(logo_path)
    return "🏫"


def get_logo_base64():
    """Read assets/rathinam_logo.png as a base64 string for crisp HTML rendering."""
    logo_path = APP_BRANDING["logo_path"]
    if not os.path.exists(logo_path):
        return ""
    with open(logo_path, "rb") as f:
        return base64.b64encode(f.read()).decode("utf-8")


def load_css():
    """Load custom mobile-first CSS from assets/style.css once per page run."""
    if os.path.exists(CSS_PATH):
        with open(CSS_PATH, "r", encoding="utf-8") as f:
            css_text = f.read()
        st.markdown(f"<style>{css_text}</style>", unsafe_allow_html=True)


def get_category_icon_svg(category):
    """Return the consistent SVG icon for Damage, Maintenance, Cleaning, or Development."""
    return CATEGORY_ICONS_SVG.get(category, CATEGORY_ICONS_SVG["Needs Review"])


def get_category_badge_html(category):
    """Return a styled HTML pill containing the category icon and name."""
    svg = get_category_icon_svg(category)
    return (
        '<span style="background-color:#F3E8FF; color:#6B21A8; padding:3px 10px; '
        'border-radius:12px; font-weight:600; font-size:0.85rem; display:inline-flex; '
        f'align-items:center; gap:5px;">{svg} {category}</span>'
    )


def get_urgency_badge_html(urgency):
    """Return a colored HTML badge for High (red), Medium (orange), or Low (green) urgency."""
    colors = {
        "High": ("#DC2626", "#FEE2E2"),
        "Medium": ("#EA580C", "#FFEDD5"),
        "Low": ("#15803D", "#DCFCE7"),
    }
    text_color, bg_color = colors.get(urgency, ("#475569", "#F1F5F9"))
    return (
        f'<span style="background-color:{bg_color}; color:{text_color}; '
        f'padding:3px 10px; border-radius:12px; font-weight:700; font-size:0.85rem; '
        f'border:1px solid {text_color}44;">{urgency}</span>'
    )


def get_status_badge_html(status):
    """Return a colored HTML badge with an icon for the complaint status."""
    style = STATUS_STYLE.get(status, {"color": "#334155", "bg": "#F1F5F9", "icon": "📌"})
    return (
        f'<span style="background-color:{style["bg"]}; color:{style["color"]}; '
        f'padding:3px 10px; border-radius:12px; font-weight:700; font-size:0.85rem;">'
        f'{style["icon"]} {status}</span>'
    )


def get_progress_bar_html(status):
    """Build a visual step progress bar: Received > Assigned > In Progress > Fixed."""
    if status == "Rejected":
        return (
            '<div class="progress-track">'
            '<div class="progress-step done">📥 Received</div>'
            '<div class="progress-step rejected">⛔ Rejected</div>'
            "</div>"
        )

    current_idx = STATUS_STEPS.index(status) if status in STATUS_STEPS else 0
    step_html_parts = []
    for idx, step_name in enumerate(STATUS_STEPS):
        icon = STATUS_STYLE[step_name]["icon"]
        if idx < current_idx:
            cls = "progress-step done"
        elif idx == current_idx:
            cls = "progress-step active"
        else:
            cls = "progress-step"
        step_html_parts.append(f'<div class="{cls}">{icon} {step_name}</div>')

    return f'<div class="progress-track">{"".join(step_html_parts)}</div>'


def render_complaint_card(complaint, sla_label="", extra_footer_html=""):
    """Render a mobile-friendly app card for a complaint with icon, badges, and progress bar."""
    cat_badge = get_category_badge_html(complaint.get("category", "Needs Review"))
    urg_badge = get_urgency_badge_html(complaint.get("urgency", "Medium"))
    status_badge = get_status_badge_html(complaint.get("status", "Received"))
    progress_html = get_progress_bar_html(complaint.get("status", "Received"))

    cid = complaint.get("id", "")
    item = complaint.get("item", "Campus Issue")
    summary = complaint.get("ai_summary") or complaint.get("raw_message") or "No summary provided."
    location = complaint.get("ai_location") or complaint.get("location_text") or "Campus"
    dept = complaint.get("department") or "Admin"
    sla_due = format_timestamp(complaint.get("sla_due_at"))
    sla_line = f"{sla_label} (Due by {sla_due})" if sla_label else f"Due by {sla_due}"

    card_html = (
        '<div class="app-card">'
        f'<div class="app-card-title">{cid} — {item}</div>'
        f'<div style="display:flex; flex-wrap:wrap; gap:6px; margin-bottom:0.6rem;">'
        f"{cat_badge} {urg_badge} {status_badge}</div>"
        f'<p style="margin:0.4rem 0 0.6rem 0;">{summary}</p>'
        f'<div class="app-card-meta"><strong>Location:</strong> {location} &nbsp;|&nbsp; '
        f'<strong>Department:</strong> {dept}</div>'
        f'<div class="app-card-meta"><strong>SLA Target:</strong> {sla_line}</div>'
        f"{progress_html}"
        f"{extra_footer_html}"
        "</div>"
    )
    st.markdown(card_html, unsafe_allow_html=True)


def setup_page(page_title, instruction_text, show_banner=True):
    """Configure page icon, Open Graph metadata, CSS, sidebar logo, banner, and instructions."""
    load_environment()
    logo_img = get_logo_image()
    full_title = (
        APP_BRANDING["project_name"]
        if page_title == APP_BRANDING["project_name"]
        else f"{page_title} | {APP_BRANDING['project_name']}"
    )

    st.set_page_config(
        page_title=full_title,
        page_icon=logo_img,
        layout="wide",
        initial_sidebar_state="auto",
    )

    load_css()

    # Open Graph style metadata where Streamlit allows HTML injection
    app_url = get_secret("APP_URL", "http://localhost:8501")
    st.markdown(
        f"""
        <meta property="og:title" content="{APP_BRANDING['project_name']} — {APP_BRANDING['college_name']}" />
        <meta property="og:description" content="{APP_BRANDING['tagline']} Report, track, and resolve campus issues with AI." />
        <meta property="og:url" content="{app_url}" />
        <meta name="theme-color" content="#9E1B9B" />
        """,
        unsafe_allow_html=True,
    )

    logo_b64 = get_logo_base64()
    with st.sidebar:
        if logo_b64:
            st.markdown(
                f'<div class="logo-surface" style="width:100%; text-align:center;">'
                f'<img src="data:image/png;base64,{logo_b64}" style="max-width:100%; height:auto;" alt="Rathinam Logo"/>'
                f"</div>",
                unsafe_allow_html=True,
            )
        st.markdown(f"### {APP_BRANDING['project_name']}")
        st.caption(f"{APP_BRANDING['tagline']}\n{APP_BRANDING['college_name']}")
        st.divider()

    if show_banner:
        st.markdown(
            f'<div class="rathinam-banner">'
            f'<h1>{page_title}</h1>'
            f'<p>{APP_BRANDING["college_name"]} • {APP_BRANDING["tagline"]}</p>'
            f"</div>",
            unsafe_allow_html=True,
        )

    if instruction_text:
        st.markdown(
            f'<div class="campus-instruction">{instruction_text}</div>',
            unsafe_allow_html=True,
        )


def render_footer():
    """Render the consistent branded student project footer at the bottom of the page."""
    st.markdown(
        f'<div class="rathinam-footer">{APP_BRANDING["footer"]}</div>',
        unsafe_allow_html=True,
    )


def generate_qr_code_bytes(url):
    """Generate a PNG QR code image in memory pointing to the given app URL."""
    qr = qrcode.QRCode(version=1, box_size=8, border=2)
    qr.add_data(url)
    qr.make(fit=True)
    img = qr.make_image(fill_color="#1E293B", back_color="#FFFFFF")
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def render_share_section():
    """Render the Share This App box with copyable link, WhatsApp share button, QR code, and install steps."""
    app_url = get_secret("APP_URL", "http://localhost:8501")
    share_msg = (
        f"Check out {APP_BRANDING['project_name']} ({APP_BRANDING['tagline']}) for "
        f"{APP_BRANDING['college_name']}! Report campus maintenance issues & track fixes here: {app_url}"
    )
    wa_url = f"https://wa.me/?text={urllib.parse.quote(share_msg)}"

    st.subheader("📲 Share This App")
    col_link, col_qr = st.columns([1.6, 1])

    with col_link:
        st.markdown(
            '<div class="share-box">'
            "<strong>Copy App Link:</strong>"
            "</div>",
            unsafe_allow_html=True,
        )
        st.code(app_url, language=None)
        st.markdown(
            f'<a href="{wa_url}" target="_blank" class="whatsapp-btn">'
            "💬 Share on WhatsApp</a>",
            unsafe_allow_html=True,
        )
        st.markdown(
            """
            <div class="share-box" style="margin-top:0.9rem;">
                <strong>📱 How to Install on Your Phone (Android Chrome):</strong>
                <ol style="margin:0.4rem 0 0 1.2rem; padding:0;">
                    <li>Open the app link in <strong>Google Chrome</strong>.</li>
                    <li>Tap the <strong>⋮ menu</strong> (top-right corner).</li>
                    <li>Choose <strong>Add to Home screen</strong> (or <strong>Install app</strong>) to launch it like a mobile app.</li>
                </ol>
            </div>
            """,
            unsafe_allow_html=True,
        )

    with col_qr:
        qr_bytes = generate_qr_code_bytes(app_url)
        st.image(qr_bytes, caption="Scan QR to open Rathinam Campus Care", width=220)


def check_rate_limit(max_per_hour=MAX_SUBMISSIONS_PER_HOUR):
    """
    Limit each user session to max_per_hour complaint submissions per rolling 60-minute window.
    Returns (allowed, remaining_count).
    """
    now_ts = time.time()
    one_hour_ago = now_ts - 3600
    history = st.session_state.get("submission_timestamps", [])
    recent = [t for t in history if t >= one_hour_ago]
    st.session_state["submission_timestamps"] = recent
    remaining = max(0, max_per_hour - len(recent))
    return len(recent) < max_per_hour, remaining


def record_submission_for_rate_limit():
    """Record a successful complaint submission timestamp in session state."""
    history = st.session_state.get("submission_timestamps", [])
    history.append(time.time())
    st.session_state["submission_timestamps"] = history
