"""
Page 1: Submit Complaint.
Validates photo + message, enforces a 5-submissions-per-hour rate limit,
classifies via Gemini AI + safety rules, detects 14-day duplicates,
uploads photos to Supabase Storage (or local fallback), and displays an app card.
"""

from datetime import datetime
import streamlit as st

from core.ai_engine import classify_complaint
from core.database import create_complaint, find_duplicate_complaints, init_db
from core.rules import CAMPUS_LOCATIONS, compute_sla_due_at, get_sla_label
from core.storage import upload_complaint_image
from core.utils import (
    check_rate_limit,
    record_submission_for_rate_limit,
    render_complaint_card,
    render_footer,
    sanitize_text,
    setup_page,
    validate_uploaded_image,
)

init_db()

setup_page(
    "Report an Issue",
    "Select your campus block and add a photo, message, or both. English, Tamil, and Tanglish are supported.",
)

st.warning(
    "Privacy & Safety Notice: Do NOT photograph people's faces, ID cards, or personal documents. "
    "Upload photos of the campus issue only."
)

allowed_now, remaining_quota = check_rate_limit()
st.caption(f"Submission limit: Up to 5 complaints per hour ({remaining_quota} remaining in your current hour).")


def _display_result_card(complaint_id, result, sla_due_at, linked_duplicate_id=None):
    """Render an app-style ticket card after the complaint is saved."""
    confidence_pct = int(round(result["confidence"] * 100))

    st.success(
        f"Complaint submitted! Your Ticket ID is **{complaint_id}**. "
        "Use this ID on the **Track Complaint** page to follow progress."
    )

    if linked_duplicate_id:
        st.info(f"Your report was linked to existing complaint **{linked_duplicate_id}**.")

    if result["needs_human_review"] == 1:
        st.warning("A staff member will verify this classification because AI confidence was low or fallback was used.")

    if result.get("rule_overridden"):
        st.info(
            f"Safety rule triggered: Urgency automatically set to **High** "
            f"(detected safety keyword: `{result.get('override_keyword')}`)."
        )

    card_payload = {
        "id": complaint_id,
        "item": result["item"],
        "category": result["category"],
        "urgency": result["urgency"],
        "status": "Received",
        "ai_summary": result["summary"],
        "ai_location": result["location"],
        "department": result["department"],
        "sla_due_at": sla_due_at,
    }
    extra_html = (
        f'<div class="app-card-meta" style="margin-top:0.65rem;">'
        f"<strong>AI Confidence:</strong> {result['confidence']:.2f} ({confidence_pct}%) &nbsp;|&nbsp; "
        f"<em>{result['reasoning']}</em></div>"
    )
    render_complaint_card(card_payload, sla_label=get_sla_label(result["urgency"]), extra_footer_html=extra_html)


def _finalize_and_save(pending_data, duplicate_target_id=None):
    """Upload optional photo to Supabase Storage (or local fallback) and save record to DB."""
    ai_res = pending_data["ai_result"]
    image_path = ""
    if pending_data["image_bytes"]:
        with st.spinner("Uploading photo securely..."):
            image_path = upload_complaint_image(pending_data["image_bytes"], pending_data["image_ext"])

    created_at = datetime.now().isoformat(timespec="seconds")
    sla_due_at = compute_sla_due_at(ai_res["urgency"], created_at)

    record = {
        "created_at": created_at,
        "student_name": pending_data["student_name"] or "Anonymous",
        "contact": pending_data["contact"],
        "raw_message": pending_data["message"],
        "image_path": image_path,
        "location_text": pending_data["location_text"],
        "category": ai_res["category"],
        "item": ai_res["item"],
        "ai_location": ai_res["location"],
        "urgency": ai_res["urgency"],
        "department": ai_res["department"],
        "ai_summary": ai_res["summary"],
        "ai_confidence": ai_res["confidence"],
        "needs_human_review": ai_res["needs_human_review"],
        "status": "Received",
        "assigned_to": "",
        "sla_due_at": sla_due_at,
        "is_duplicate_of": duplicate_target_id,
        "is_sample": 0,
    }

    complaint_id = create_complaint(record)
    record_submission_for_rate_limit()
    st.session_state["last_saved_ticket"] = {
        "complaint_id": complaint_id,
        "result": ai_res,
        "sla_due_at": sla_due_at,
        "linked_duplicate_id": duplicate_target_id,
    }
    st.session_state.pop("pending_complaint", None)


if "last_saved_ticket" in st.session_state and "pending_complaint" not in st.session_state:
    saved = st.session_state.pop("last_saved_ticket")
    _display_result_card(
        saved["complaint_id"],
        saved["result"],
        saved["sla_due_at"],
        saved["linked_duplicate_id"],
    )

if "pending_complaint" in st.session_state:
    pending = st.session_state["pending_complaint"]
    dups = pending["duplicates"]
    st.warning(
        f"Possible duplicate detected! There are already {len(dups)} open complaint(s) for "
        f"**{pending['location_text']}** under **{pending['ai_result']['category']}** in the last 14 days:"
    )
    for d in dups[:3]:
        st.markdown(
            f"- **{d['id']}** ({d['status']}, {d['urgency']} urgency): {d['ai_summary'] or d['raw_message']}"
        )

    primary_dup_id = dups[0]["id"]
    btn_col1, btn_col2, btn_col3 = st.columns(3)
    with btn_col1:
        if st.button("Add me to existing complaint", type="primary", width="stretch"):
            _finalize_and_save(pending, duplicate_target_id=primary_dup_id)
            st.rerun()
    with btn_col2:
        if st.button("Submit anyway (new issue)", width="stretch"):
            _finalize_and_save(pending, duplicate_target_id=None)
            st.rerun()
    with btn_col3:
        if st.button("Cancel", width="stretch"):
            st.session_state.pop("pending_complaint", None)
            st.rerun()

with st.form("submit_complaint_form", clear_on_submit=False):
    col_left, col_right = st.columns(2)

    with col_left:
        student_name = st.text_input("Your Name (optional)", placeholder="Leave blank to submit as Anonymous")
        contact = st.text_input(
            "Contact Email or Phone (optional, visible only to logged-in staff)",
            placeholder="e.g., 9876543210 or name@rathinam.in",
        )
        selected_block = st.selectbox("Location (Block / Area)", CAMPUS_LOCATIONS)
        location_detail = st.text_input(
            "Exact Room / Floor / Spot (optional, or specify if 'Other')",
            placeholder="e.g., 2nd Floor Room 204, near staircase",
        )

    with col_right:
        uploaded_file = st.file_uploader(
            "Upload Photo (JPG or PNG, max 5 MB)",
            type=["jpg", "jpeg", "png"],
        )
        message = st.text_area(
            "Complaint Message (English, Tamil, or Tanglish)",
            height=145,
            placeholder="Example: Block A 2nd floor fan odala, or Switchboard sparking near water cooler...",
        )

    submitted = st.form_submit_button("Analyze & Submit Complaint", type="primary", width="stretch")

if submitted:
    allowed, _ = check_rate_limit()
    if not allowed:
        st.error("Rate limit reached: You can submit up to 5 complaints per hour. Please try again later.")
        st.stop()

    clean_name = sanitize_text(student_name) or "Anonymous"
    clean_contact = sanitize_text(contact)
    clean_message = sanitize_text(message)
    clean_detail = sanitize_text(location_detail)

    location_for_db = clean_detail if (selected_block == "Other" and clean_detail) else selected_block
    location_for_ai = f"{selected_block} - {clean_detail}" if clean_detail else selected_block

    img_ok, img_error, img_bytes, img_ext = validate_uploaded_image(uploaded_file)
    if not img_ok:
        st.error(img_error)
        st.stop()

    if not clean_message and not img_bytes:
        st.error("Please provide at least a photo or a message describing the issue.")
        st.stop()

    with st.spinner("Analyzing your photo and message with Rathinam Campus Care AI..."):
        ai_result = classify_complaint(img_bytes, clean_message, location_for_ai)

    duplicates = find_duplicate_complaints(location_for_db, ai_result["category"], days=14)

    pending_payload = {
        "student_name": clean_name,
        "contact": clean_contact,
        "message": clean_message,
        "location_text": location_for_db,
        "image_bytes": img_bytes,
        "image_ext": img_ext,
        "ai_result": ai_result,
        "duplicates": duplicates,
    }

    if duplicates:
        st.session_state["pending_complaint"] = pending_payload
        st.rerun()
    else:
        _finalize_and_save(pending_payload, duplicate_target_id=None)
        saved = st.session_state.pop("last_saved_ticket")
        _display_result_card(
            saved["complaint_id"],
            saved["result"],
            saved["sla_due_at"],
            saved["linked_duplicate_id"],
        )

render_footer()
