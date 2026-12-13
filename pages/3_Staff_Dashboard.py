"""
Page 3: Staff Dashboard.
Protected by username + bcrypt password authentication against the staff_users table.
Shows KPI cards, filtered & sorted complaints (High urgency first, oldest first, overdue highlighted),
app-style selected complaint card, contact info (visible only to logged-in staff), and CSV export.
"""

import os
from datetime import datetime
import pandas as pd
import streamlit as st

from core.database import (
    authenticate_staff,
    get_all_complaints,
    get_complaint_by_id,
    get_quick_stats,
    get_status_history,
    init_db,
    update_complaint_by_staff,
)
from core.rules import CATEGORIES, STATUS_OPTIONS, URGENCY_LEVELS, get_sla_label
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
    "Staff Maintenance Dashboard",
    "Sign in with your staff account to triage complaints, assign technicians, view contact details, correct AI labels, and export reports.",
)

if "staff_user" not in st.session_state:
    st.session_state["staff_user"] = None

if not st.session_state["staff_user"]:
    st.info("First-time setup: Sign in with username `admin` and your `STAFF_PASSWORD` (default `staff123`).")
    with st.form("staff_login_form"):
        username = st.text_input("Username", placeholder="e.g., admin")
        password = st.text_input("Password", type="password")
        login_btn = st.form_submit_button("Sign In to Staff Dashboard", type="primary", width="stretch")
    if login_btn:
        user = authenticate_staff(sanitize_text(username), password)
        if user:
            st.session_state["staff_user"] = user
            st.rerun()
        else:
            st.error("Invalid username or password.")
    render_footer()
    st.stop()

current_user = st.session_state["staff_user"]
with st.sidebar:
    st.success(f"Signed in as **{current_user['full_name']}** ({current_user['role']})")
    if st.button("Sign Out", width="stretch"):
        st.session_state["staff_user"] = None
        st.rerun()

# Top KPI metric cards
stats = get_quick_stats()
m1, m2, m3, m4, m5 = st.columns(5)
m1.metric("Total Complaints", stats["total"])
m2.metric("Open", stats["open"])
m3.metric("High Urgency Open", stats["high_open"])
m4.metric("Overdue (Past SLA)", stats["overdue"])
m5.metric("Fixed This Week", stats["fixed_this_week"])

st.divider()

all_rows = get_all_complaints()
if not all_rows:
    st.info("No complaints yet. Be the first to report an issue.")
    render_footer()
    st.stop()

now = datetime.now()
urgency_rank_map = {"High": 0, "Medium": 1, "Low": 2}

enriched_rows = []
for r in all_rows:
    is_open = r["status"] not in ("Fixed", "Rejected")
    is_overdue = False
    if is_open and r.get("sla_due_at"):
        try:
            is_overdue = datetime.fromisoformat(r["sla_due_at"]) < now
        except ValueError:
            is_overdue = False

    created_date = None
    try:
        created_date = datetime.fromisoformat(r["created_at"]).date()
    except ValueError:
        pass

    row_copy = dict(r)
    row_copy["is_overdue"] = is_overdue
    row_copy["created_date"] = created_date
    row_copy["urgency_rank"] = urgency_rank_map.get(r["urgency"], 3)
    enriched_rows.append(row_copy)

# Sort: High urgency first, then oldest first
enriched_rows.sort(key=lambda x: (x["urgency_rank"], x["created_at"]))

st.subheader("Filter Complaints")
f1, f2, f3, f4 = st.columns(4)
with f1:
    all_cats = sorted(list({r["category"] for r in enriched_rows if r.get("category")}))
    sel_cats = st.multiselect("Category", options=all_cats, default=all_cats)
with f2:
    sel_urg = st.multiselect("Urgency", options=URGENCY_LEVELS, default=URGENCY_LEVELS)
with f3:
    all_depts = sorted(list({r["department"] for r in enriched_rows if r.get("department")}))
    sel_depts = st.multiselect("Department", options=all_depts, default=all_depts)
with f4:
    sel_statuses = st.multiselect("Status", options=STATUS_OPTIONS, default=STATUS_OPTIONS)

f5, f6 = st.columns([2, 1])
valid_dates = [r["created_date"] for r in enriched_rows if r["created_date"] is not None]
min_date = min(valid_dates) if valid_dates else now.date()
max_date = max(valid_dates) if valid_dates else now.date()

with f5:
    date_range = st.date_input(
        "Created Date Range",
        value=(min_date, max_date),
        min_value=min_date,
        max_value=max_date,
    )
with f6:
    only_human_review = st.checkbox("Only 'Needs Human Review'", value=False)

if isinstance(date_range, tuple) and len(date_range) == 2:
    start_date, end_date = date_range
else:
    start_date = end_date = date_range

filtered = []
for r in enriched_rows:
    if r["category"] not in sel_cats:
        continue
    if r["urgency"] not in sel_urg:
        continue
    if r["department"] not in sel_depts:
        continue
    if r["status"] not in sel_statuses:
        continue
    if r["created_date"] and not (start_date <= r["created_date"] <= end_date):
        continue
    if only_human_review and int(r.get("needs_human_review", 0)) != 1:
        continue
    filtered.append(r)

st.write(f"Showing **{len(filtered)}** of {len(enriched_rows)} complaints (sorted by High urgency first, then oldest first).")

if filtered:
    display_cols = [
        "id",
        "urgency",
        "status",
        "category",
        "item",
        "location_text",
        "department",
        "assigned_to",
        "sla_due_at",
        "needs_human_review",
        "is_overdue",
        "created_at",
    ]
    df = pd.DataFrame(filtered)[display_cols].copy()
    df["needs_human_review"] = df["needs_human_review"].apply(lambda v: "Yes" if v == 1 else "No")
    df["Overdue"] = df["is_overdue"].apply(lambda v: "OVERDUE" if v else "On Time")
    df = df.drop(columns=["is_overdue"])

    def highlight_overdue(row):
        # Highlight overdue open complaint rows in light red
        if row["Overdue"] == "OVERDUE":
            return ["background-color: #FEE2E2; color: #7F1D1D"] * len(row)
        return [""] * len(row)

    styled_df = df.style.apply(highlight_overdue, axis=1)
    st.dataframe(styled_df, width="stretch", hide_index=True)

    export_df = pd.DataFrame(filtered).drop(columns=["urgency_rank", "created_date"])
    csv_bytes = export_df.to_csv(index=False).encode("utf-8")
    st.download_button(
        label="Export Filtered Complaints as CSV",
        data=csv_bytes,
        file_name=f"rathinam_complaints_{datetime.now().strftime('%Y%m%d_%H%M')}.csv",
        mime="text/csv",
    )
else:
    st.info("No complaints match your selected filters. Try clearing one or more filters.")
    render_footer()
    st.stop()

st.divider()
st.subheader("Inspect & Update Selected Complaint")

selected_id = st.selectbox("Select Complaint ID", [r["id"] for r in filtered])
selected = get_complaint_by_id(selected_id)

if selected:
    detail_col, action_col = st.columns([1.2, 1])

    with detail_col:
        # Contact details are shown ONLY here to logged-in staff
        staff_extra = (
            f'<div class="app-card-meta" style="margin-top:0.65rem;">'
            f"<strong>Student:</strong> {selected['student_name'] or 'Anonymous'} &nbsp;|&nbsp; "
            f"<strong>Contact (Staff-only):</strong> {selected['contact'] or 'Not provided'}<br/>"
            f"<strong>AI Confidence:</strong> {selected['ai_confidence']:.2f} &nbsp;|&nbsp; "
            f"<strong>Submitted:</strong> {format_timestamp(selected['created_at'])}</div>"
        )
        render_complaint_card(
            selected,
            sla_label=get_sla_label(selected.get("urgency", "Medium")),
            extra_footer_html=staff_extra,
        )

        if selected.get("is_sample") == 1:
            st.caption("Sample seeded record (is_sample = 1)")

        st.write(f"**Original Student Message:** {selected['raw_message'] or '(No text message)'}")

        if selected.get("is_duplicate_of"):
            st.info(f"Marked as duplicate of **{selected['is_duplicate_of']}**")

        if selected.get("image_path"):
            img_src = get_display_image_source(selected["image_path"])
            if img_src.startswith(("http://", "https://")) or os.path.exists(img_src):
                st.image(img_src, caption="Uploaded Complaint Photo", width=360)

        with st.expander("View Status History"):
            hist = get_status_history(selected["id"])
            for h in hist:
                st.markdown(
                    f"- `{format_timestamp(h['changed_at'])}` | "
                    f"{h['old_status'] or 'Start'} -> **{h['new_status']}** "
                    f"({h['changed_by']}) — {h['note']}"
                )

    with action_col:
        st.markdown("#### Update Status & Correct AI")
        category_choices = sorted(list(set(CATEGORIES + [selected["category"]])))
        current_cat_idx = category_choices.index(selected["category"])
        current_urg_idx = URGENCY_LEVELS.index(selected["urgency"]) if selected["urgency"] in URGENCY_LEVELS else 1
        current_status_idx = STATUS_OPTIONS.index(selected["status"]) if selected["status"] in STATUS_OPTIONS else 0

        with st.form("staff_update_form"):
            new_status = st.selectbox("Workflow Status", STATUS_OPTIONS, index=current_status_idx)
            assigned_to = st.text_input("Assigned Staff / Technician", value=selected["assigned_to"] or "")
            new_category = st.selectbox(
                "Category (correct if AI was wrong)",
                category_choices,
                index=current_cat_idx,
            )
            new_urgency = st.selectbox(
                "Urgency (correct if AI was wrong)",
                URGENCY_LEVELS,
                index=current_urg_idx,
            )
            note = st.text_area("Action Note", placeholder="e.g., Replaced damaged switchboard and tested.")
            save_btn = st.form_submit_button("Save Update", type="primary", width="stretch")

        if save_btn:
            with st.spinner("Saving update..."):
                ok = update_complaint_by_staff(
                    complaint_id=selected["id"],
                    new_status=new_status,
                    assigned_to=sanitize_text(assigned_to),
                    note=sanitize_text(note),
                    new_category=new_category,
                    new_urgency=new_urgency,
                    changed_by=current_user["full_name"],
                )
            if ok:
                st.success(f"Updated {selected['id']} successfully!")
                st.rerun()
            else:
                st.error("Failed to update complaint.")

render_footer()
