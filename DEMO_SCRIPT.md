# 5-Minute Demo Script — Campus Complaint AI

Use this step-by-step script during your project demo or viva.

## Before You Start
1. Ensure `.env` has your `GEMINI_API_KEY` (or leave it unset to demonstrate the safe offline fallback).
2. Run the app:
   ```powershell
   streamlit run app.py
   ```
3. Keep `http://localhost:8501` open in your browser.

---

## Minute 0:00 – 0:45 | Home Page & Problem Context (`app.py`)
1. Show the **Home** page and explain the problem: students currently report broken fans or sparks on WhatsApp, where urgent issues get lost.
2. Point out the **Live Campus Snapshot** cards (seeded automatically from SQLite on first run).

## Minute 0:45 – 1:45 | Submit a High-Urgency Complaint (`1_Submit_Complaint.py`)
1. Open **Submit Complaint** from the sidebar.
2. Point out the **privacy warning** (no faces or ID cards) and explain that name/contact are optional.
3. Select **Block**: `Hostel`, **Exact Spot**: `1st Floor Corridor`.
4. Type a Tanglish/English safety message:
   > `Hostel 1st floor switchboard la spark varuthu and shock adikuthu`
   *(Optional: upload a sample photo under 5 MB.)*
5. Click **Analyze & Submit Complaint**.
6. Highlight the **Result Card**:
   - Generated ID (e.g., `CMP-0009`)
   - **High** urgency red badge + **4 hours** SLA
   - Department (`Electrical`) and one-line AI summary
   - Mention that even if AI guessed lower, `rules.py` guarantees `High` urgency on safety keywords.

## Minute 1:45 – 2:30 | Duplicate Detection (`1_Submit_Complaint.py`)
1. Still on **Submit Complaint**, select **Block**: `Block A` and enter:
   > `Block A seminar hall bench leg is broken again`
2. Click **Analyze & Submit Complaint**.
3. Show the **Duplicate Warning** detecting the existing open `Block A` `Damage` complaint (`CMP-0007`) from the last 14 days.
4. Click **Add me to existing complaint** to show how `is_duplicate_of` links the new report to `CMP-0007`.

## Minute 2:30 – 3:30 | Staff Dashboard (`3_Staff_Dashboard.py`)
1. Open **Staff Dashboard** and enter the password (`staff123` by default).
2. Point out the **5 metric cards** (including **High Urgency Open** and **Overdue**).
3. Show the complaint table sorted **High urgency first, then oldest first**, with **OVERDUE** rows highlighted in red.
4. Select `CMP-0009` (or `CMP-0001`), assign a technician (e.g., `Mr. Murugan`), change status to `In Progress`, add a note, and optionally adjust category/urgency to demonstrate `ai_corrections`.
5. Click **Save Update**, then click **Export Filtered Complaints as CSV**.

## Minute 3:30 – 4:15 | Track Complaint & Feedback Auto-Reopen (`2_Track_Complaint.py`)
1. Open **Track Complaint** and enter `CMP-0009` to show the live **Status Timeline** updated by staff.
2. Now enter `CMP-0004` (a seeded `Fixed` Library cleaning complaint with no feedback yet).
3. Submit a **2-star** rating with comment `"Dustbin near back row still full"`.
4. Show that the app **automatically reopens** `CMP-0004` back to **In Progress** with the note `"Reopened due to low rating"`.

## Minute 4:15 – 5:00 | Analytics & AI Declaration (`4_Analytics.py` & `5_About_and_AI_Declaration.py`)
1. Open **Analytics** and walk through:
   - Category, Location, Weekly Trend, Urgency, Resolution Time, and Feedback Rating charts
   - **Repeat Problem Hotspots** (locations with 3+ complaints)
   - **AI Accuracy** percentage computed from `ai_corrections`
   - **AI Executive Insights** (cached, refreshes only on button click)
2. Open **About & AI Declaration** to show the Graphviz system flow diagram and the AI tools transparency table.
