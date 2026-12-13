"""
Page 2: Track Complaint.
Displays an app-style complaint card with visual progress bar, timeline from status_history,
photo from Supabase Storage or local folder, and 1-5 star feedback when Fixed.
"""

import os
import streamlit as st

from core.database import (
    get_complaint_by_id,
    get_feedback_for_complaint,
    get_status_history,
    init_db,
    submit_feedback,
)
from core.rules import get_sla_label
from core.utils import (
    format_timestamp,
    get_display_image_source,
    render_complaint_card,
    render_footer,
    sanitize_text,
    setup_page,
)

init_db()

setup_page(
    "Track Complaint",
    "Enter your Ticket ID (e.g., CMP-0001 or CMP-0004) to view live progress, timeline updates, and submit feedback.",
)

complaint_id_input = st.text_input(
    "Complaint Ticket ID",
    placeholder="e.g., CMP-0001",
    help="You received this ID right after submitting your complaint.",
)

if not complaint_id_input:
    st.info("Enter your Complaint ID above to view its live status card and timeline.")
    render_footer()
    st.stop()

cid = sanitize_text(complaint_id_input).upper()
with st.spinner(f"Looking up {cid}..."):
    complaint = get_complaint_by_id(cid)

if not complaint:
    st.error(f"No complaint found with ID `{cid}`. Please check your ticket ID and try again.")
    render_footer()
    st.stop()

assigned_text = complaint["assigned_to"] or "Pending assignment"
extra_html = (
    f'<div class="app-card-meta" style="margin-top:0.65rem;">'
    f"<strong>Assigned To:</strong> {assigned_text} &nbsp;|&nbsp; "
    f"<strong>Submitted:</strong> {format_timestamp(complaint['created_at'])} "
    f"by {complaint['student_name'] or 'Anonymous'}</div>"
)
render_complaint_card(
    complaint,
    sla_label=get_sla_label(complaint.get("urgency", "Medium")),
    extra_footer_html=extra_html,
)

if complaint.get("is_duplicate_of"):
    st.info(f"This report is linked to an existing complaint: **{complaint['is_duplicate_of']}**")

# Show uploaded photo (URL from Supabase Storage or local file path) — never expose contact details publicly
if complaint.get("image_path"):
    img_src = get_display_image_source(complaint["image_path"])
    if img_src.startswith(("http://", "https://")) or os.path.exists(img_src):
        with st.expander("View Submitted Photo"):
            st.image(img_src, width=380)

st.subheader("Status Timeline")
history = get_status_history(complaint["id"])
if not history:
    st.info("No status updates recorded yet.")
else:
    for item in history:
        transition = (
            f"{item['old_status']} -> **{item['new_status']}**"
            if item["old_status"]
            else f"**{item['new_status']}**"
        )
        st.markdown(
            f"- `{format_timestamp(item['changed_at'])}` | {transition} "
            f"*(by {item['changed_by'] or 'System'})* — {item['note'] or ''}"
        )

st.divider()
existing_feedback = get_feedback_for_complaint(complaint["id"])

if complaint["status"] == "Fixed" and not existing_feedback:
    st.subheader("Rate This Resolution")
    st.write("Was the issue resolved properly? Your feedback verifies repair quality.")
    with st.form("feedback_form"):
        rating = st.slider("Rating (1 = Very Poor, 5 = Excellent)", min_value=1, max_value=5, value=5)
        comment = st.text_area("Comments (optional)", placeholder="Share whether the repair worked well...")
        submit_fb = st.form_submit_button("Submit Feedback", type="primary", width="stretch")

    if submit_fb:
        reopened = submit_feedback(complaint["id"], rating, sanitize_text(comment))
        if reopened:
            st.warning(
                "Thank you for your feedback. Because the rating was 2 or below, "
                "this complaint was automatically reopened (**In Progress**) for follow-up."
            )
        else:
            st.success("Thank you! Your feedback has been recorded.")
        st.rerun()
elif existing_feedback:
    st.subheader("Student Feedback Recorded")
    stars = "⭐" * int(existing_feedback["rating"])
    st.write(f"**Rating:** {stars} ({existing_feedback['rating']}/5)")
    if existing_feedback.get("comment"):
        st.write(f"**Comment:** {existing_feedback['comment']}")
    st.caption(f"Submitted on {format_timestamp(existing_feedback['submitted_at'])}")
else:
    st.info("The feedback form will appear here once this complaint is marked as **Fixed**.")

render_footer()
