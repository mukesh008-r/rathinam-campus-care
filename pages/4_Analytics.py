"""
Page 4: Analytics.
Visualizes Rathinam Campus Care trends with Plotly charts in brand colors,
ranks repeat problem hotspots (3+ complaints), computes AI accuracy from ai_corrections,
and generates cached plain-English insights using Gemini.
"""

from datetime import datetime
import pandas as pd
import plotly.express as px
import streamlit as st

from core.ai_engine import generate_insights
from core.database import get_analytics_data, init_db
from core.theme import THEME_COLORS
from core.utils import render_footer, setup_page

init_db()

setup_page(
    "Campus Analytics & Insights",
    "Explore complaint trends, department response times, repeat problem hotspots, AI accuracy, and maintenance insights.",
)

data = get_analytics_data()
complaints = data["complaints"]
history = data["history"]
feedback = data["feedback"]
corrections = data["corrections"]

if not complaints:
    st.info("No complaints yet. Be the first to report an issue.")
    render_footer()
    st.stop()

df = pd.DataFrame(complaints)
df["created_dt"] = pd.to_datetime(df["created_at"], errors="coerce")

total_complaints = len(df)
corrected_complaint_ids = {c["complaint_id"] for c in corrections}
ai_accuracy_pct = (
    ((total_complaints - len(corrected_complaint_ids)) / total_complaints) * 100.0
    if total_complaints > 0
    else 100.0
)

open_count = int((~df["status"].isin(["Fixed", "Rejected"])).sum())
avg_rating_overall = (
    round(sum(f["rating"] for f in feedback) / len(feedback), 2) if feedback else None
)

k1, k2, k3, k4 = st.columns(4)
k1.metric("Total Complaints", total_complaints)
k2.metric("Open Complaints", open_count)
k3.metric("AI Accuracy", f"{ai_accuracy_pct:.1f}%", help="Complaints not corrected by staff in the ai_corrections table.")
k4.metric("Avg Student Rating", f"{avg_rating_overall}/5" if avg_rating_overall is not None else "No ratings")

st.divider()

brand_palette = [
    THEME_COLORS["primary"],
    THEME_COLORS["secondary"],
    THEME_COLORS["accent"],
    "#16A34A",
    "#64748B",
]

c1, c2 = st.columns(2)
with c1:
    st.subheader("Complaints per Category")
    cat_counts = df["category"].value_counts().reset_index()
    cat_counts.columns = ["Category", "Count"]
    fig_cat = px.bar(
        cat_counts,
        x="Category",
        y="Count",
        color="Category",
        color_discrete_sequence=brand_palette,
    )
    fig_cat.update_layout(showlegend=False, margin=dict(t=20, b=20))
    st.plotly_chart(fig_cat, width="stretch")

with c2:
    st.subheader("Top 10 Locations by Complaints")
    loc_counts = df["location_text"].fillna("Unknown").value_counts().head(10).reset_index()
    loc_counts.columns = ["Location", "Count"]
    fig_loc = px.bar(
        loc_counts,
        x="Count",
        y="Location",
        orientation="h",
        color="Count",
        color_continuous_scale=["#E0F2FE", THEME_COLORS["secondary"], THEME_COLORS["primary"]],
    )
    fig_loc.update_layout(yaxis={"categoryorder": "total ascending"}, margin=dict(t=20, b=20))
    st.plotly_chart(fig_loc, width="stretch")

c3, c4 = st.columns(2)
with c3:
    st.subheader("Complaints per Week Trend")
    trend_df = df.dropna(subset=["created_dt"]).copy()
    trend_df["Week"] = trend_df["created_dt"].dt.to_period("W").apply(lambda p: str(p.start_time.date()))
    weekly_counts = trend_df.groupby("Week").size().reset_index(name="Count").sort_values("Week")
    fig_trend = px.line(
        weekly_counts,
        x="Week",
        y="Count",
        markers=True,
        color_discrete_sequence=[THEME_COLORS["primary"]],
    )
    fig_trend.update_layout(margin=dict(t=20, b=20))
    st.plotly_chart(fig_trend, width="stretch")

with c4:
    st.subheader("Urgency Distribution")
    urg_counts = df["urgency"].value_counts().reset_index()
    urg_counts.columns = ["Urgency", "Count"]
    fig_urg = px.pie(
        urg_counts,
        names="Urgency",
        values="Count",
        color="Urgency",
        color_discrete_map={"High": "#DC2626", "Medium": "#F07822", "Low": "#16A34A"},
        hole=0.42,
    )
    fig_urg.update_layout(margin=dict(t=20, b=20))
    st.plotly_chart(fig_urg, width="stretch")

c5, c6 = st.columns(2)
with c5:
    st.subheader("Avg Resolution Time per Department (Hours)")
    fixed_times = {}
    for h in history:
        if h["new_status"] == "Fixed":
            fixed_times[h["complaint_id"]] = h["changed_at"]

    res_rows = []
    for comp in complaints:
        if comp["status"] == "Fixed" and comp["id"] in fixed_times:
            try:
                start_dt = datetime.fromisoformat(comp["created_at"])
                end_dt = datetime.fromisoformat(fixed_times[comp["id"]])
                hours = max(0.0, (end_dt - start_dt).total_seconds() / 3600.0)
                res_rows.append({"Department": comp["department"], "Hours": hours})
            except ValueError:
                pass

    if res_rows:
        res_df = pd.DataFrame(res_rows).groupby("Department", as_index=False)["Hours"].mean()
        res_df["Hours"] = res_df["Hours"].round(1)
        fig_res = px.bar(
            res_df,
            x="Department",
            y="Hours",
            color_discrete_sequence=[THEME_COLORS["secondary"]],
        )
        fig_res.update_layout(margin=dict(t=20, b=20))
        st.plotly_chart(fig_res, width="stretch")
    else:
        st.info("No resolved complaints with completion timestamps yet.")

with c6:
    st.subheader("Avg Feedback Rating per Department")
    if feedback:
        fb_df = pd.DataFrame(feedback)
        merged_fb = fb_df.merge(df[["id", "department"]], left_on="complaint_id", right_on="id", how="left")
        dept_ratings = merged_fb.groupby("department", as_index=False)["rating"].mean()
        dept_ratings.columns = ["Department", "Average Rating"]
        dept_ratings["Average Rating"] = dept_ratings["Average Rating"].round(2)
        fig_fb = px.bar(
            dept_ratings,
            x="Department",
            y="Average Rating",
            range_y=[0, 5],
            color_discrete_sequence=[THEME_COLORS["accent"]],
        )
        fig_fb.update_layout(margin=dict(t=20, b=20))
        st.plotly_chart(fig_fb, width="stretch")
    else:
        st.info("No student feedback ratings submitted yet.")

st.divider()

left_sec, right_sec = st.columns(2)
with left_sec:
    st.subheader("Repeat Problem Hotspots (3+ Complaints)")
    loc_series = df["location_text"].fillna("Unknown").value_counts()
    hotspots = loc_series[loc_series >= 3]
    if hotspots.empty:
        st.info("No locations have reached 3 or more complaints yet.")
    else:
        for rank, (loc_name, cnt) in enumerate(hotspots.items(), start=1):
            st.markdown(f"**#{rank} — {loc_name}**: {int(cnt)} complaints")

with right_sec:
    st.subheader("AI Classification Accuracy")
    st.write(
        f"**{ai_accuracy_pct:.1f}%** of complaints ({total_complaints - len(corrected_complaint_ids)} out of {total_complaints}) "
        "did not require staff corrections to AI-predicted category or urgency."
    )
    if corrections:
        corr_df = pd.DataFrame(corrections)[["complaint_id", "field", "ai_value", "corrected_value"]]
        st.dataframe(corr_df, width="stretch", hide_index=True)

st.divider()

st.subheader("AI Executive Insights for Maintenance Head")
top_cat = df["category"].value_counts().idxmax() if not df.empty else "N/A"
aggregated_stats = {
    "total_complaints": total_complaints,
    "open_complaints": open_count,
    "top_category": top_cat,
    "by_category": df["category"].value_counts().to_dict(),
    "by_urgency": df["urgency"].value_counts().to_dict(),
    "by_department": df["department"].value_counts().to_dict(),
    "hotspots": [f"{loc} ({int(cnt)})" for loc, cnt in df["location_text"].value_counts().items() if cnt >= 3],
    "ai_accuracy_pct": round(ai_accuracy_pct, 1),
    "average_feedback_rating": avg_rating_overall,
}

if "cached_analytics_insights" not in st.session_state:
    st.session_state["cached_analytics_insights"] = generate_insights(aggregated_stats)

if st.button("Regenerate AI Insights", type="primary"):
    with st.spinner("Generating fresh observations with Gemini AI..."):
        st.session_state["cached_analytics_insights"] = generate_insights(aggregated_stats)

st.markdown(st.session_state["cached_analytics_insights"])

render_footer()
