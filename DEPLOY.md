# Deployment Guide — Rathinam Campus Care

Follow these beginner-friendly steps to publish **Rathinam Campus Care** online so every student and staff member at Rathinam College can open it from their phone or laptop.

---

## Step 1: Create a Free Supabase Project (Database + Image Storage)

1. Go to [supabase.com](https://supabase.com/) and sign up / log in (GitHub sign-in is easiest).
2. Click **New Project**.
   - **Name:** `rathinam-campus-care`
   - **Database Password:** Choose a strong password and **save it in Notepad** (you will need it in Step 2).
   - **Region:** Pick **South Asia (Mumbai)** for fastest speed in Tamil Nadu.
3. Wait ~1–2 minutes for the database to finish provisioning.

### Create the Storage Bucket for Complaint Photos
1. In the left sidebar of Supabase, click **Storage**.
2. Click **New bucket**.
3. **Name:** `complaint-images` (must match this exact name).
4. Turn **ON** the toggle **Public bucket** (so photos display cleanly by URL inside the app).
5. Click **Create bucket**.

---

## Step 2: Copy Your Supabase Keys and Database URL

1. **Database URL (`DATABASE_URL`):**
   - In Supabase, click **Project Settings** (gear icon at bottom-left) -> **Database** (or click the **Connect** button at the top).
   - Under **Connection string -> URI** (choose **Session pooler** or **Transaction pooler** for IPv4 compatibility with Streamlit Cloud!), copy the PostgreSQL URI.
   - Replace `[YOUR-PASSWORD]` with the database password you saved in Step 1.
   - Example:
     ```text
     postgresql://postgres.abcdefghijkl:YourPasswordHere@aws-0-ap-south-1.pooler.supabase.com:5432/postgres
     ```

2. **Supabase URL & Key (`SUPABASE_URL` and `SUPABASE_KEY`):**
   - Go to **Project Settings -> API** (or **Data API**).
   - Copy **Project URL** -> this is `SUPABASE_URL`.
   - Copy **service_role** secret key (or **anon public** key if you add a Storage upload policy; `service_role` works out-of-the-box for server-side uploads from Streamlit!) -> this is `SUPABASE_KEY`.

3. **Gemini API Key (`GEMINI_API_KEY`):**
   - Go to [Google AI Studio](https://aistudio.google.com/apikey), click **Create API key**, and copy it.

---

## Step 3: Push Your Code to GitHub (Without Secrets)

1. Make sure `.env` and `.streamlit/secrets.toml` are **NOT** committed (they are already listed in `.gitignore`).
2. Create a new repository on [github.com](https://github.com/new), e.g., `rathinam-campus-care`.
3. Run these commands inside your `campus_complaint_ai` project folder:
   ```powershell
   git init
   git add .
   git status   # Double-check that .env and data/ are NOT listed!
   git commit -m "Initial commit: Rathinam Campus Care"
   git branch -M main
   git remote add origin https://github.com/<YOUR_GITHUB_USERNAME>/rathinam-campus-care.git
   git push -u origin main
   ```

---

## Step 4: Deploy on Streamlit Community Cloud

1. Go to [share.streamlit.io](https://share.streamlit.io/) and sign in with your **GitHub** account.
2. Click **Create app** -> **Yep, I have an app**.
3. Fill in:
   - **Repository:** `<YOUR_GITHUB_USERNAME>/rathinam-campus-care`
   - **Branch:** `main`
   - **Main file path:** `app.py`
4. Click **Advanced settings...** -> **Secrets**, and paste the following (replacing with your real values):
   ```toml
   GEMINI_API_KEY = "AIzaSy..."
   DATABASE_URL = "postgresql://postgres.xxxx:YourPassword@aws-0-ap-south-1.pooler.supabase.com:5432/postgres"
   SUPABASE_URL = "https://xxxx.supabase.co"
   SUPABASE_KEY = "eyJhbGciOi..."
   STAFF_PASSWORD = "ChooseAStrongAdminPassword"
   APP_URL = "https://rathinam-campus-care.streamlit.app"
   ```
5. Click **Deploy!**. Wait 2–3 minutes for Streamlit Cloud to install `requirements.txt` and start the app.
   - On first launch, the app automatically creates all 5 PostgreSQL tables in Supabase, seeds the 8 sample complaints, and creates the default `admin` staff account.

---

## Step 5: Set `APP_URL` to Your Final Live Link

1. Once deployed, copy your exact live URL from the browser address bar (for example, `https://rathinam-campus-care-mukesh.streamlit.app`).
2. In Streamlit Community Cloud, open **Manage app -> Settings -> Secrets**.
3. Update `APP_URL` to your exact live URL and save:
   ```toml
   APP_URL = "https://rathinam-campus-care-mukesh.streamlit.app"
   ```
4. Reboot/rerun the app. Your **Share This App** link, **WhatsApp share button**, and **QR code** will now point directly to your live Rathinam Campus Care app!
