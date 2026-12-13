# Campus Complaint AI

An AI-powered campus complaint management system built for an engineering college in Tamil Nadu, India. Students can report damage, maintenance, cleaning, or development requests using photos and messages in **English, Tamil, or Tanglish**, while staff get automated urgency triage, SLA tracking, duplicate detection, and analytics.

## What the Project Does

- **Replaces informal WhatsApp/verbal complaints** with unique tracked ticket IDs (`CMP-0001`, `CMP-0002`, ...).
- **Understands photos and multilingual text** (English, Tamil, Tanglish) using Google Gemini multimodal AI.
- **Protects student safety** with a deterministic rule-based override in `core/rules.py` that forces `High` urgency whenever dangerous keywords (like sparking, electric shock, broken glass, or fire) appear.
- **Prevents duplicate work** by warning students if an open complaint already exists for the same block and category within the last 14 days.
- **Tracks SLA deadlines** (`High` = 4 hours, `Medium` = 48 hours, `Low` = 7 days) and highlights overdue tickets on the Staff Dashboard.
- **Closes the feedback loop**: once a complaint is `Fixed`, students can submit a 1–5 star rating; ratings of `2` or below automatically reopen the ticket as `In Progress`.
- **Protects privacy**: contact details are never sent to Gemini and are hidden on all public pages (visible only on the password-protected Staff Dashboard).

## Screenshots (Placeholders)

> Replace these placeholders with actual screenshots from your running app before final submission.

- `[Screenshot Placeholder 1: Home Page & Live Campus Snapshot]`
- `[Screenshot Placeholder 2: Submit Complaint Page with AI Triage Card]`
- `[Screenshot Placeholder 3: Track Complaint Timeline & Feedback Form]`
- `[Screenshot Placeholder 4: Staff Dashboard with Overdue Highlighting]`
- `[Screenshot Placeholder 5: Analytics Charts & Repeat Problem Hotspots]`

## Step-by-Step Windows Setup

### 1. Install Python (3.10+)
1. Download Python 3.10 or newer from [python.org](https://www.python.org/downloads/).
2. During installation, check **"Add Python to PATH"**.
3. Verify in PowerShell or Command Prompt:
   ```powershell
   python --version
   ```

### 2. Open the Project Folder & Create a Virtual Environment
```powershell
cd path\to\campus_complaint_ai
python -m venv venv
.\venv\Scripts\Activate.ps1
```
*(If PowerShell blocks script activation, run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` once, or use Command Prompt with `venv\Scripts\activate.bat`.)*

### 3. Install Requirements
```powershell
python -m pip install -r requirements.txt
```

### 4. Get a Gemini API Key from Google AI Studio
1. Go to [Google AI Studio](https://aistudio.google.com/apikey) and sign in with your Google account.
2. Click **Create API key** and copy the generated key.

### 5. Create `.env` from `.env.example`
1. Copy `.env.example` to a new file named `.env` in the project root:
   ```powershell
   copy .env.example .env
   ```
2. Open `.env` in Notepad and replace `your_gemini_api_key_here` with your actual Gemini API key:
   ```env
   GEMINI_API_KEY=your_actual_key_here
   STAFF_PASSWORD=staff123
   ```
*(Never commit `.env` to GitHub. It is already listed in `.gitignore`.)*

### 6. Run the App
```powershell
streamlit run app.py
```
Your browser will open at `http://localhost:8501`. On first run, `data/campus.db` is created automatically and seeded with 8 sample complaints (`CMP-0001` to `CMP-0008`).

## Folder Explanation

```text
campus_complaint_ai/
├── app.py                            # Home page: intro, quick stats, and navigation links
├── pages/
│   ├── 1_Submit_Complaint.py         # Student submission form, AI card, duplicate check
│   ├── 2_Track_Complaint.py          # Public status lookup, timeline, and 1-5 star feedback
│   ├── 3_Staff_Dashboard.py          # Password-gated staff view, filters, updates, CSV export
│   ├── 4_Analytics.py                # Plotly charts, hotspots, AI accuracy, Gemini insights
│   └── 5_About_and_AI_Declaration.py # Problem statement, Graphviz flow diagram, AI declaration
├── core/
│   ├── database.py                   # All SQLite table creation, seeding, and SQL queries
│   ├── ai_engine.py                  # All Google Gemini API calls + safe fallback logic
│   ├── rules.py                      # Categories, departments, SLA rules, safety keyword overrides
│   └── utils.py                      # Image validation/saving, badges, page layout, .env loader
├── tests/
│   ├── test_rules.py                 # Unit tests for urgency safety overrides and SLA times
│   └── test_database.py              # Unit tests for seeding, duplicate detection, and reopen rule
├── uploads/                          # Saved complaint photos (renamed with safe random UUIDs)
├── data/                             # Stores campus.db (auto-created on first run)
├── requirements.txt                  # Python package dependencies
├── .env.example                      # Template for environment variables
├── DEMO_SCRIPT.md                    # 5-minute viva / project demo walkthrough
└── README.md                         # Project documentation
```

## How the AI Part Works (In Simple Language)

1. **Privacy First:** Only the complaint message, optional photo, and campus location are sent to Gemini—never the student's name or phone/email.
2. **Structured Output:** We give Gemini a strict system prompt explaining our 4 campus categories (`Damage`, `Maintenance`, `Cleaning`, `Development Request`), 7 departments, urgency definitions, and instructions for Tamil/Tanglish. Gemini replies in clean JSON format with the classification, confidence score (`0` to `1`), and a one-sentence reason.
3. **Safety Net (Rules Override):** After Gemini replies, `core/rules.py` scans the message and AI reasoning for dangerous keywords (such as `"spark"`, `"shock"`, `"broken glass"`, `"shock adikuthu"`, `"thee"`). If any hazard keyword is found, the system forces urgency to `High` even if the AI predicted `Medium` or `Low`.
4. **Human-in-the-Loop:** If Gemini's confidence is below `0.60`, or if the API key is missing/network fails, the complaint is flagged (`needs_human_review = 1`) with a safe default so no complaint is ever lost.
5. **Measuring AI Accuracy:** Whenever staff correct an AI category or urgency on the Staff Dashboard, the change is saved in the `ai_corrections` table so the Analytics page can display real AI accuracy.

## Running Unit Tests

```powershell
pytest
```
