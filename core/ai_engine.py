"""
AI Engine module for Campus Complaint AI.
All Google Gemini API calls (multimodal complaint classification and analytics insights)
live in this file. No student name or contact details are ever sent to the AI.
"""

import json
import logging
import os

from google import genai
from google.genai import types

from core.rules import (
    CATEGORIES,
    DEPARTMENTS,
    URGENCY_LEVELS,
    apply_urgency_safety_override,
    map_default_department,
)
from core.theme import get_secret

logger = logging.getLogger(__name__)

DEFAULT_MODEL = "gemini-2.5-flash"

SYSTEM_PROMPT = """
You are an AI complaint triage assistant for an engineering college campus in Tamil Nadu, India.
Analyze the student's complaint message (which may be in English, Tamil, or Tanglish - Tamil written in English letters) and/or the attached photo.

Classify the complaint into EXACTLY ONE of these 4 categories:
- Damage: broken, cracked, shattered, burnt, or physically damaged campus property.
- Maintenance: equipment or fixtures not working properly (fan, light, tap leak, AC, projector, Wi-Fi, door).
- Cleaning: dirty rooms/washrooms, overflowing dustbins, garbage, bad odor, pest/hygiene issues.
- Development Request: request for new facilities, upgrades, extra equipment, or general campus improvements.

Route to EXACTLY ONE allowed department:
- Electrical
- Plumbing
- Civil
- Housekeeping
- IT/Network
- Furniture/Carpentry
- Admin

Set urgency using these exact rules:
- High: electric shock risk, exposed wires, sparks, water leakage near electrical points, broken glass, structural cracks, fire risk, blocked emergency exit, accessibility ramp blocked, sewage overflow.
- Medium: non-working fan, light, tap, AC, projector, broken bench or door.
- Low: cosmetic issues, painting, minor cleaning, general suggestions.

Additional instructions:
- Understand Tamil and Tanglish phrases accurately (for example: "fan odala" = fan not working, "current shock adikuthu" = electric shock risk, "thanni leak aaguthu" = water leaking).
- Return a concise one-line English summary suitable for maintenance staff.
- Set confidence between 0.0 and 1.0 based on how clear the image and message are.
- Provide reasoning in exactly one short English sentence.
""".strip()


def _detect_image_mime_type(image_bytes):
    """Detect whether image bytes are PNG or JPEG from the file header."""
    if image_bytes.startswith(b"\x89PNG"):
        return "image/png"
    return "image/jpeg"


def _build_safe_fallback(message, location, reason_note):
    """Build a safe default classification when the AI API key is missing or fails."""
    clean_msg = (message or "").strip()
    if clean_msg:
        short_summary = clean_msg[:110] + ("..." if len(clean_msg) > 110 else "")
    else:
        short_summary = "Photo complaint submitted for manual staff verification."

    # Still apply safety keyword override so dangerous complaints get High urgency even offline
    final_urgency, overridden, keyword = apply_urgency_safety_override(
        clean_msg, "", "Medium"
    )
    fallback_dept = map_default_department("Needs Review", clean_msg)

    return {
        "category": "Needs Review",
        "item": "Unspecified Item",
        "location": location or "Campus",
        "urgency": final_urgency,
        "department": fallback_dept,
        "summary": short_summary,
        "confidence": 0.0,
        "reasoning": reason_note,
        "needs_human_review": 1,
        "rule_overridden": overridden,
        "override_keyword": keyword,
        "ai_fallback_used": True,
    }


def _get_gemini_client():
    """Create and return a Gemini client if a valid API key is configured."""
    api_key = get_secret("GEMINI_API_KEY")
    if not api_key or api_key == "your_gemini_api_key_here":
        return None
    return genai.Client(api_key=api_key)


def classify_complaint(image_bytes_or_none, message, location):
    """
    Classify a student complaint using Gemini (multimodal: optional image + text + location).
    Retries once on transient errors and always falls back safely if Gemini fails.
    """
    client = _get_gemini_client()
    if client is None:
        return _build_safe_fallback(
            message,
            location,
            "GEMINI_API_KEY is not set; assigned safe default for human review.",
        )

    model_name = get_secret("GEMINI_MODEL", DEFAULT_MODEL) or DEFAULT_MODEL

    response_schema = types.Schema(
        type=types.Type.OBJECT,
        properties={
            "category": types.Schema(type=types.Type.STRING, enum=CATEGORIES),
            "item": types.Schema(type=types.Type.STRING),
            "location": types.Schema(type=types.Type.STRING),
            "urgency": types.Schema(type=types.Type.STRING, enum=URGENCY_LEVELS),
            "department": types.Schema(type=types.Type.STRING, enum=DEPARTMENTS),
            "summary": types.Schema(type=types.Type.STRING),
            "confidence": types.Schema(type=types.Type.NUMBER),
            "reasoning": types.Schema(type=types.Type.STRING),
        },
        required=[
            "category",
            "item",
            "location",
            "urgency",
            "department",
            "summary",
            "confidence",
            "reasoning",
        ],
    )

    user_prompt = (
        f"Reported campus block/location: {location or 'Not specified'}\n"
        f"Student message (may be English, Tamil, or Tanglish): {message or '(No text message, see attached photo)'}"
    )

    contents = [user_prompt]
    if image_bytes_or_none:
        mime_type = _detect_image_mime_type(image_bytes_or_none)
        contents.append(types.Part.from_bytes(data=image_bytes_or_none, mime_type=mime_type))

    last_error = None
    # Try once, then retry once on error
    for attempt in range(2):
        try:
            response = client.models.generate_content(
                model=model_name,
                contents=contents,
                config=types.GenerateContentConfig(
                    system_instruction=SYSTEM_PROMPT,
                    response_mime_type="application/json",
                    response_schema=response_schema,
                    temperature=0.2,
                ),
            )

            raw_text = (response.text or "").strip()
            parsed = json.loads(raw_text)

            category = parsed.get("category", "Needs Review")
            if category not in CATEGORIES:
                category = "Needs Review"

            department = parsed.get("department", "Admin")
            if department not in DEPARTMENTS:
                department = map_default_department(category, message)

            ai_urgency = parsed.get("urgency", "Medium")
            if ai_urgency not in URGENCY_LEVELS:
                ai_urgency = "Medium"

            try:
                confidence = float(parsed.get("confidence", 0.5))
            except (TypeError, ValueError):
                confidence = 0.5
            confidence = max(0.0, min(1.0, confidence))

            reasoning = str(parsed.get("reasoning", "")).strip() or "Classified by Gemini AI."
            item = str(parsed.get("item", "")).strip() or "Campus Item"
            ai_location = str(parsed.get("location", "")).strip() or (location or "Campus")
            summary = str(parsed.get("summary", "")).strip() or (message or "Campus complaint")

            # Apply mandatory safety keyword override from rules.py
            final_urgency, overridden, matched_kw = apply_urgency_safety_override(
                message, reasoning, ai_urgency
            )
            if overridden:
                reasoning = f"{reasoning} [Safety rule overrode urgency to High due to '{matched_kw}'.]"

            needs_review = 1 if (confidence < 0.6 or category == "Needs Review") else 0

            return {
                "category": category,
                "item": item,
                "location": ai_location,
                "urgency": final_urgency,
                "department": department,
                "summary": summary,
                "confidence": confidence,
                "reasoning": reasoning,
                "needs_human_review": needs_review,
                "rule_overridden": overridden,
                "override_keyword": matched_kw,
                "ai_fallback_used": False,
            }
        except Exception as exc:
            last_error = exc
            logger.warning("Gemini classification attempt %d failed: %s", attempt + 1, exc)

    return _build_safe_fallback(
        message,
        location,
        f"AI unavailable after retry ({type(last_error).__name__}); routed for manual review.",
    )


def generate_insights(summary_stats_dict):
    """
    Send aggregated (non-personal) campus complaint stats to Gemini and return
    3 plain-English observations for the maintenance head.
    """
    client = _get_gemini_client()
    if client is None:
        return _build_offline_insights(summary_stats_dict)

    model_name = get_secret("GEMINI_MODEL", DEFAULT_MODEL) or DEFAULT_MODEL
    prompt = (
        "You are advising the Head of Campus Maintenance at an engineering college in Tamil Nadu.\n"
        "Based ONLY on the aggregated statistics below (no personal data), write exactly 3 short, "
        "plain-English bullet points highlighting key patterns, urgent risks, or action items.\n\n"
        f"Aggregated stats:\n{json.dumps(summary_stats_dict, indent=2)}"
    )

    for attempt in range(2):
        try:
            response = client.models.generate_content(
                model=model_name,
                contents=prompt,
                config=types.GenerateContentConfig(temperature=0.3),
            )
            text = (response.text or "").strip()
            if text:
                return text
        except Exception as exc:
            logger.warning("Gemini insights attempt %d failed: %s", attempt + 1, exc)

    return _build_offline_insights(summary_stats_dict)


def _build_offline_insights(stats):
    """Create a clean 3-bullet fallback summary if Gemini API is unavailable."""
    total = stats.get("total_complaints", 0)
    open_count = stats.get("open_complaints", 0)
    top_cat = stats.get("top_category", "N/A")
    hotspots = stats.get("hotspots", [])
    hotspot_text = ", ".join(hotspots[:3]) if hotspots else "none with 3+ complaints yet"
    accuracy = stats.get("ai_accuracy_pct", 100.0)

    return (
        f"- **Workload Overview:** Out of {total} total complaints, {open_count} are currently open, "
        f"with **{top_cat}** being the most frequent category.\n"
        f"- **Repeat Hotspots:** Locations needing preventive inspection (3+ complaints): **{hotspot_text}**.\n"
        f"- **AI Triage Performance:** Current AI classification agreement with staff is **{accuracy:.1f}%** "
        "(offline summary shown because GEMINI_API_KEY is not active)."
    )
