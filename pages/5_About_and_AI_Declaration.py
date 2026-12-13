"""
Page 5: About and AI Declaration.
Shows the Rathinam Campus Care problem statement, objectives, Graphviz flow diagram,
editable AI tools declaration table, sharing section (link, WhatsApp, QR), and footer.
"""

import pandas as pd
import streamlit as st

from core.database import init_db
from core.theme import APP_BRANDING
from core.utils import render_footer, render_share_section, setup_page

# ---------------------------------------------------------------------------
# EDITABLE CONFIGURATION: Update this list to customize your AI Tools table.
# ---------------------------------------------------------------------------
AI_TOOLS_DECLARATION = [
    {
        "AI Tool / Service": "Google Gemini API (gemini-2.5-flash)",
        "Purpose in Project": "Multimodal classification of student photos and English/Tamil/Tanglish text into category, item, urgency, and department.",
        "Human / Rule Safeguard": "Rule-based safety keyword override in core/rules.py + manual review flag when confidence < 0.60.",
    },
    {
        "AI Tool / Service": "Google Gemini API (Analytics Insights)",
        "Purpose in Project": "Generates 3 plain-English summary observations for the maintenance head from aggregated statistics.",
        "Human / Rule Safeguard": "Only non-personal aggregate counts are sent; maintenance head reviews and acts on recommendations.",
    },
    {
        "AI Tool / Service": "AI Coding Assistant",
        "Purpose in Project": "Assisted in structuring modular Python code, mobile-friendly CSS, Supabase integration, and unit tests.",
        "Human / Rule Safeguard": "Student reviewed, tested, and verified all logic, prompts, and campus workflows.",
    },
]

STUDENT_OWN_WORK_NOTE = (
    "Original Work Declaration: Campus problem observation at Rathinam College, student feedback survey, "
    "test photographs, department routing rules, and final system validation "
    "were carried out independently by Mukesh, B.E. CSE (AIML)."
)
# ---------------------------------------------------------------------------

init_db()

setup_page(
    "About & AI Declaration",
    f"Learn about {APP_BRANDING['project_name']}, how the AI workflow operates, and how to share the app across campus.",
)

st.subheader("1. Problem Statement")
st.write(
    f"At {APP_BRANDING['college_name']}, students often report broken fans, leaking taps, electrical hazards, "
    "and cleaning issues informally via WhatsApp groups or verbally. Because there is no central ticket ID, "
    "SLA tracking, or urgency triage, dangerous hazards can get missed and students never know whether an issue was fixed."
)

st.subheader("2. Project Objectives")
st.markdown(
    """
    - **Mobile-First Multilingual Reporting:** Let students submit photos and text in English, Tamil, or Tanglish from their phones.
    - **AI + Safety Triage:** Automatically classify category, item, department, and urgency, backed by rule-based High-urgency overrides.
    - **Duplicate Prevention & SLA Tracking:** Detect repeat reports within 14 days and track SLA deadlines (4h / 48h / 7 days).
    - **Closed-Loop Accountability:** Provide live status progress bars (`Received > Assigned > In Progress > Fixed`) and auto-reopen tickets rated 2 stars or below.
    - **Data-Driven Maintenance:** Surface repeat problem hotspots and AI accuracy metrics for campus management.
    """
)

st.subheader("3. System Flow Block Diagram")
st.graphviz_chart(
    """
    digraph RathinamCampusCareFlow {
        rankdir=LR;
        node [shape=box, style="rounded,filled", fillcolor="#F5E6F5", color="#9E1B9B", fontname="Arial", fontsize=11];
        edge [color="#118CD1", penwidth=1.5];

        student [label="Student Input\\n(Photo + Tamil/Tanglish/English)"];
        ai [label="AI Engine\\n(Gemini + Safety Rules)"];
        classify [label="Classification &\\nDuplicate Check"];
        staff [label="Staff Dashboard\\n(Bcrypt Auth & Updates)"];
        fix [label="Maintenance Fix\\n(SLA Tracked)"];
        feedback [label="Student Feedback\\n(1-5 Star Rating)"];
        analytics [label="Analytics &\\nHotspot Insights", fillcolor="#FFF7ED", color="#F07822"];

        student -> ai -> classify -> staff -> fix -> feedback -> analytics;
        feedback -> staff [label="Rating <= 2\\nAuto-Reopen", style=dashed, color="#DC2626", fontcolor="#DC2626"];
        analytics -> staff [label="Preventive\\nActions", style=dotted, color="#F07822"];
    }
    """
)

st.subheader("4. AI Tools & Academic Integrity Declaration")
st.table(pd.DataFrame(AI_TOOLS_DECLARATION))
st.info(STUDENT_OWN_WORK_NOTE)

st.divider()
render_share_section()

render_footer()
