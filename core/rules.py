"""
Rules module for Campus Complaint AI.
Contains campus dropdown lists, SLA resolution times, department fallback mapping,
and the safety keyword override rule that forces High urgency on dangerous issues.
"""

import logging
from datetime import datetime, timedelta

logger = logging.getLogger(__name__)

# Allowed complaint categories
CATEGORIES = [
    "Damage",
    "Maintenance",
    "Cleaning",
    "Development Request",
]

# Allowed campus maintenance departments
DEPARTMENTS = [
    "Electrical",
    "Plumbing",
    "Civil",
    "Housekeeping",
    "IT/Network",
    "Furniture/Carpentry",
    "Admin",
]

# Allowed urgency levels
URGENCY_LEVELS = ["High", "Medium", "Low"]

# Allowed complaint workflow statuses
STATUS_OPTIONS = ["Received", "Assigned", "In Progress", "Fixed", "Rejected"]

# Campus locations shown in the Submit page dropdown
CAMPUS_LOCATIONS = [
    "Block A",
    "Block B",
    "Library",
    "Hostel",
    "Mess",
    "Canteen",
    "Ground",
    "Parking",
    "Washroom",
    "Other",
]

# SLA resolution target in hours for each urgency level
SLA_HOURS = {
    "High": 4,
    "Medium": 48,
    "Low": 168,  # 7 days
}

# Human-readable SLA labels for UI display
SLA_LABELS = {
    "High": "4 hours",
    "Medium": "48 hours (2 days)",
    "Low": "7 days",
}

# Safety keywords in English, Tanglish, and Tamil that always force High urgency
HIGH_URGENCY_SAFETY_KEYWORDS = [
    # English safety hazards
    "electric shock",
    "shock",
    "exposed wire",
    "open wire",
    "live wire",
    "wire",
    "spark",
    "sparks",
    "sparking",
    "short circuit",
    "fire",
    "smoke",
    "burning",
    "broken glass",
    "shattered glass",
    "glass",
    "structural crack",
    "wall crack",
    "crack",
    "leak near socket",
    "leaking near socket",
    "water near socket",
    "leakage near electrical",
    "water near switch",
    "leaking near switch",
    "emergency exit",
    "ramp blocked",
    "sewage overflow",
    "sewage",
    # Tanglish safety hazards
    "shock adikuthu",
    "shock adikkuthu",
    "current adikuthu",
    "current adikkuthu",
    "thee",
    "theepori",
    "puga",
    "kasivu",
    "kannadi",
    "wire veliya",
    "short aaguthu",
    "minsaaram",
    # Tamil script safety hazards
    "ஷாக்",
    "தீ",
    "புகை",
    "கசிவு",
    "மின்கசிவு",
    "கண்ணாடி",
    "விரிசல்",
]


def compute_sla_due_at(urgency, created_at=None):
    """Compute the SLA due timestamp (ISO string) based on complaint urgency."""
    hours = SLA_HOURS.get(urgency, 48)
    if created_at:
        base_dt = datetime.fromisoformat(created_at)
    else:
        base_dt = datetime.now()
    due_dt = base_dt + timedelta(hours=hours)
    return due_dt.isoformat(timespec="seconds")


def get_sla_label(urgency):
    """Return a plain-English SLA duration string for a given urgency level."""
    return SLA_LABELS.get(urgency, "48 hours (2 days)")


def apply_urgency_safety_override(message, ai_reasoning, current_urgency):
    """
    Check message and AI reasoning for safety hazard keywords.
    If found, force urgency to 'High' and return (final_urgency, was_overridden, matched_keyword).
    """
    combined_text = f"{message or ''} {ai_reasoning or ''}".lower()

    for keyword in HIGH_URGENCY_SAFETY_KEYWORDS:
        if keyword.lower() in combined_text:
            if current_urgency != "High":
                logger.warning(
                    "Safety rule overrode urgency from '%s' to 'High' (matched keyword: '%s').",
                    current_urgency,
                    keyword,
                )
                return "High", True, keyword
            return "High", False, keyword

    # Also catch water/leakage near electrical points even if worded flexibly
    water_words = ["water", "leak", "leaking", "leakage", "thanni", "kasivu"]
    electrical_words = ["socket", "switch", "switchboard", "plug", "electrical", "wiring"]
    has_water = any(w in combined_text for w in water_words)
    has_electrical = any(e in combined_text for e in electrical_words)
    if has_water and has_electrical:
        if current_urgency != "High":
            logger.warning(
                "Safety rule overrode urgency from '%s' to 'High' (water near electrical point).",
                current_urgency,
            )
            return "High", True, "water near electrical point"
        return "High", False, "water near electrical point"

    return current_urgency, False, None


def map_default_department(category, text=""):
    """Fallback helper to guess a department using simple keywords if AI fails."""
    lower_text = (text or "").lower()

    if any(w in lower_text for w in ["fan", "light", "wire", "switch", "socket", "ac", "projector", "shock", "power"]):
        return "Electrical"
    if any(w in lower_text for w in ["tap", "pipe", "water", "leak", "drain", "flush", "sewage", "toilet"]):
        return "Plumbing"
    if any(w in lower_text for w in ["wifi", "wi-fi", "internet", "network", "lan", "router", "computer"]):
        return "IT/Network"
    if any(w in lower_text for w in ["bench", "chair", "desk", "door", "table", "cupboard", "wood"]):
        return "Furniture/Carpentry"
    if any(w in lower_text for w in ["clean", "dust", "trash", "garbage", "dustbin", "sweep", "mop", "smell"]):
        return "Housekeeping"
    if any(w in lower_text for w in ["wall", "crack", "roof", "floor", "tile", "glass", "window", "ramp", "road"]):
        return "Civil"

    if category == "Cleaning":
        return "Housekeeping"
    return "Admin"
