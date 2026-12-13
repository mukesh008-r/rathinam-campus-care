"""
Database module for Rathinam Campus Care.
Supports hosted PostgreSQL (Supabase via DATABASE_URL) in production,
and automatically falls back to local SQLite when DATABASE_URL is not set or during unit tests.
Uses parameterized queries everywhere to prevent SQL injection.
"""

import os
import sqlite3
from datetime import datetime, timedelta

import bcrypt
import psycopg2
from psycopg2.extras import RealDictCursor

from core.theme import get_secret

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_DB_PATH = os.path.join(BASE_DIR, "data", "campus.db")


def is_postgres_enabled(db_path=None):
    """Return True when DATABASE_URL is configured and no explicit SQLite test path is given."""
    if db_path is not None:
        return False
    db_url = get_secret("DATABASE_URL")
    return bool(db_url)


def get_connection(db_path=None):
    """Open and return a database connection (PostgreSQL if DATABASE_URL is set, else SQLite)."""
    if is_postgres_enabled(db_path):
        db_url = get_secret("DATABASE_URL")
        conn = psycopg2.connect(db_url, cursor_factory=RealDictCursor)
        return conn, True

    target_path = db_path or DEFAULT_DB_PATH
    db_folder = os.path.dirname(target_path)
    if db_folder:
        os.makedirs(db_folder, exist_ok=True)
    conn = sqlite3.connect(target_path)
    conn.row_factory = sqlite3.Row
    return conn, False


def _sql(query, use_pg):
    """Convert SQLite '?' placeholders to PostgreSQL '%s' placeholders when using Postgres."""
    if use_pg:
        return query.replace("?", "%s")
    return query


def init_db(db_path=None):
    """Create all database tables if they do not exist and seed sample data if empty."""
    conn, use_pg = get_connection(db_path)
    try:
        cursor = conn.cursor()
        auto_id = "SERIAL PRIMARY KEY" if use_pg else "INTEGER PRIMARY KEY AUTOINCREMENT"

        # Main complaints table
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS complaints (
                id TEXT PRIMARY KEY,
                created_at TEXT NOT NULL,
                student_name TEXT,
                contact TEXT,
                raw_message TEXT,
                image_path TEXT,
                location_text TEXT,
                category TEXT,
                item TEXT,
                ai_location TEXT,
                urgency TEXT,
                department TEXT,
                ai_summary TEXT,
                ai_confidence REAL,
                needs_human_review INTEGER DEFAULT 0,
                status TEXT DEFAULT 'Received',
                assigned_to TEXT,
                sla_due_at TEXT,
                is_duplicate_of TEXT,
                is_sample INTEGER DEFAULT 0
            )
            """
        )

        # Tracks every status change for the timeline view
        cursor.execute(
            f"""
            CREATE TABLE IF NOT EXISTS status_history (
                id {auto_id},
                complaint_id TEXT NOT NULL,
                old_status TEXT,
                new_status TEXT NOT NULL,
                changed_by TEXT,
                note TEXT,
                changed_at TEXT NOT NULL
            )
            """
        )

        # Stores student star ratings and comments after a complaint is fixed
        cursor.execute(
            f"""
            CREATE TABLE IF NOT EXISTS feedback (
                id {auto_id},
                complaint_id TEXT NOT NULL,
                rating INTEGER NOT NULL,
                comment TEXT,
                submitted_at TEXT NOT NULL
            )
            """
        )

        # Stores corrections made by staff when the AI category or urgency was wrong
        cursor.execute(
            f"""
            CREATE TABLE IF NOT EXISTS ai_corrections (
                id {auto_id},
                complaint_id TEXT NOT NULL,
                field TEXT NOT NULL,
                ai_value TEXT,
                corrected_value TEXT,
                corrected_at TEXT NOT NULL
            )
            """
        )

        # Stores staff login accounts with bcrypt-hashed passwords
        cursor.execute(
            f"""
            CREATE TABLE IF NOT EXISTS staff_users (
                id {auto_id},
                username TEXT UNIQUE NOT NULL,
                full_name TEXT NOT NULL,
                role TEXT DEFAULT 'Staff',
                department TEXT DEFAULT 'All',
                password_hash TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
            """
        )

        conn.commit()
        seed_sample_data(conn, use_pg=use_pg)
        seed_default_staff_user(conn, use_pg=use_pg)
    finally:
        conn.close()


def seed_default_staff_user(conn, use_pg=False):
    """Create the initial admin account using STAFF_PASSWORD if staff_users is empty."""
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) AS cnt FROM staff_users")
    count = cursor.fetchone()["cnt"]
    if count > 0:
        return

    default_pw = get_secret("STAFF_PASSWORD", "staff123") or "staff123"
    pw_hash = bcrypt.hashpw(default_pw.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")
    now_iso = datetime.now().isoformat(timespec="seconds")

    cursor.execute(
        _sql(
            """
            INSERT INTO staff_users (username, full_name, role, department, password_hash, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            use_pg,
        ),
        ("admin", "Campus Maintenance Admin", "Admin", "All", pw_hash, now_iso),
    )
    conn.commit()


def seed_sample_data(conn, use_pg=False):
    """Insert 8 realistic sample complaints only when the complaints table is empty."""
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) AS cnt FROM complaints")
    count = cursor.fetchone()["cnt"]
    if count > 0:
        return

    now = datetime.now()

    def ts(days_ago=0, hours_ago=0):
        # Helper to format timestamps relative to the current time
        dt = now - timedelta(days=days_ago, hours=hours_ago)
        return dt.isoformat(timespec="seconds")

    def sla_from(created_iso, hours):
        # Helper to compute SLA deadline from creation time
        dt = datetime.fromisoformat(created_iso) + timedelta(hours=hours)
        return dt.isoformat(timespec="seconds")

    c1_time = ts(days_ago=0, hours_ago=6)
    c2_time = ts(days_ago=1, hours_ago=2)
    c3_time = ts(days_ago=3, hours_ago=4)
    c4_time = ts(days_ago=5, hours_ago=1)
    c5_time = ts(days_ago=4, hours_ago=3)
    c6_time = ts(days_ago=6, hours_ago=0)
    c7_time = ts(days_ago=2, hours_ago=5)
    c8_time = ts(days_ago=8, hours_ago=2)

    sample_complaints = [
        {
            "id": "CMP-0001",
            "created_at": c1_time,
            "student_name": "Karthik R",
            "contact": "karthik.ece@rathinam.in",
            "raw_message": "Switchboard near Hostel 2nd floor corridor is sparking when switched on and water is leaking nearby.",
            "image_path": "",
            "location_text": "Hostel",
            "category": "Damage",
            "item": "Switchboard",
            "ai_location": "Hostel 2nd Floor Corridor",
            "urgency": "High",
            "department": "Electrical",
            "ai_summary": "Sparking switchboard with nearby water leak in Hostel 2nd floor corridor.",
            "ai_confidence": 0.95,
            "needs_human_review": 0,
            "status": "Assigned",
            "assigned_to": "Mr. Murugan (Electrician)",
            "sla_due_at": sla_from(c1_time, 4),
            "is_duplicate_of": None,
            "is_sample": 1,
        },
        {
            "id": "CMP-0002",
            "created_at": c2_time,
            "student_name": "Priya S",
            "contact": "9876543210",
            "raw_message": "Block A room 204 ceiling fan romba slow-a suthuthu, making loud noise during class.",
            "image_path": "",
            "location_text": "Block A",
            "category": "Maintenance",
            "item": "Ceiling Fan",
            "ai_location": "Block A Room 204",
            "urgency": "Medium",
            "department": "Electrical",
            "ai_summary": "Ceiling fan in Block A Room 204 is running slowly and making loud noise.",
            "ai_confidence": 0.91,
            "needs_human_review": 0,
            "status": "In Progress",
            "assigned_to": "Mr. Selvam (Electrical Tech)",
            "sla_due_at": sla_from(c2_time, 48),
            "is_duplicate_of": None,
            "is_sample": 1,
        },
        {
            "id": "CMP-0003",
            "created_at": c3_time,
            "student_name": "Anonymous",
            "contact": "",
            "raw_message": "Washroom near Block A ground floor tap is leaking continuously and floor is slippery.",
            "image_path": "",
            "location_text": "Block A",
            "category": "Maintenance",
            "item": "Water Tap",
            "ai_location": "Block A Ground Floor Washroom",
            "urgency": "Medium",
            "department": "Plumbing",
            "ai_summary": "Continuous water tap leak in Block A ground floor washroom.",
            "ai_confidence": 0.89,
            "needs_human_review": 0,
            "status": "Fixed",
            "assigned_to": "Mr. Ravi (Plumber)",
            "sla_due_at": sla_from(c3_time, 48),
            "is_duplicate_of": None,
            "is_sample": 1,
        },
        {
            "id": "CMP-0004",
            "created_at": c4_time,
            "student_name": "Divya M",
            "contact": "divya.cse@rathinam.in",
            "raw_message": "Library reading hall dustbins are overflowing since yesterday morning.",
            "image_path": "",
            "location_text": "Library",
            "category": "Cleaning",
            "item": "Dustbin",
            "ai_location": "Library Reading Hall",
            "urgency": "Low",
            "department": "Housekeeping",
            "ai_summary": "Overflowing dustbins in the Library reading hall need clearing.",
            "ai_confidence": 0.93,
            "needs_human_review": 0,
            "status": "Fixed",
            "assigned_to": "Ms. Lakshmi (Housekeeping)",
            "sla_due_at": sla_from(c4_time, 168),
            "is_duplicate_of": None,
            "is_sample": 1,
        },
        {
            "id": "CMP-0005",
            "created_at": c5_time,
            "student_name": "Arun Kumar",
            "contact": "arun.mech@rathinam.in",
            "raw_message": "Broken glass window pane near Hostel staircase 1st floor, students might get cut.",
            "image_path": "",
            "location_text": "Hostel",
            "category": "Damage",
            "item": "Window Glass",
            "ai_location": "Hostel 1st Floor Staircase",
            "urgency": "High",
            "department": "Civil",
            "ai_summary": "Shattered window glass pane on Hostel 1st floor staircase poses injury risk.",
            "ai_confidence": 0.96,
            "needs_human_review": 0,
            "status": "Fixed",
            "assigned_to": "Mr. Kumar (Civil Maintenance)",
            "sla_due_at": sla_from(c5_time, 4),
            "is_duplicate_of": None,
            "is_sample": 1,
        },
        {
            "id": "CMP-0006",
            "created_at": c6_time,
            "student_name": "Sneha V",
            "contact": "sneha.it@rathinam.in",
            "raw_message": "Need additional Wi-Fi access point in Hostel 3rd floor study room because signal drops often.",
            "image_path": "",
            "location_text": "Hostel",
            "category": "Development Request",
            "item": "Wi-Fi Access Point",
            "ai_location": "Hostel 3rd Floor Study Room",
            "urgency": "Low",
            "department": "IT/Network",
            "ai_summary": "Request for a new Wi-Fi access point in Hostel 3rd floor study room.",
            "ai_confidence": 0.88,
            "needs_human_review": 0,
            "status": "Received",
            "assigned_to": "",
            "sla_due_at": sla_from(c6_time, 168),
            "is_duplicate_of": None,
            "is_sample": 1,
        },
        {
            "id": "CMP-0007",
            "created_at": c7_time,
            "student_name": "Vignesh P",
            "contact": "",
            "raw_message": "Two wooden benches in Block A seminar hall have loose legs and shaky backrest.",
            "image_path": "",
            "location_text": "Block A",
            "category": "Damage",
            "item": "Wooden Bench",
            "ai_location": "Block A Seminar Hall",
            "urgency": "Medium",
            "department": "Furniture/Carpentry",
            "ai_summary": "Two damaged wooden benches in Block A seminar hall require carpentry repair.",
            "ai_confidence": 0.55,
            "needs_human_review": 1,
            "status": "Received",
            "assigned_to": "",
            "sla_due_at": sla_from(c7_time, 48),
            "is_duplicate_of": None,
            "is_sample": 1,
        },
        {
            "id": "CMP-0008",
            "created_at": c8_time,
            "student_name": "Anonymous",
            "contact": "",
            "raw_message": "Request to install personal gaming console in the Canteen common area.",
            "image_path": "",
            "location_text": "Canteen",
            "category": "Development Request",
            "item": "Gaming Console",
            "ai_location": "Canteen Common Area",
            "urgency": "Low",
            "department": "Admin",
            "ai_summary": "Student request to add a gaming console in the Canteen.",
            "ai_confidence": 0.84,
            "needs_human_review": 0,
            "status": "Rejected",
            "assigned_to": "Campus Admin Office",
            "sla_due_at": sla_from(c8_time, 168),
            "is_duplicate_of": None,
            "is_sample": 1,
        },
    ]

    insert_complaint_sql = _sql(
        """
        INSERT INTO complaints (
            id, created_at, student_name, contact, raw_message, image_path,
            location_text, category, item, ai_location, urgency, department,
            ai_summary, ai_confidence, needs_human_review, status,
            assigned_to, sla_due_at, is_duplicate_of, is_sample
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        use_pg,
    )

    for c in sample_complaints:
        cursor.execute(
            insert_complaint_sql,
            (
                c["id"], c["created_at"], c["student_name"], c["contact"],
                c["raw_message"], c["image_path"], c["location_text"],
                c["category"], c["item"], c["ai_location"], c["urgency"],
                c["department"], c["ai_summary"], c["ai_confidence"],
                c["needs_human_review"], c["status"], c["assigned_to"],
                c["sla_due_at"], c["is_duplicate_of"], c["is_sample"],
            ),
        )

    history_entries = [
        ("CMP-0001", None, "Received", "System", "Complaint submitted and classified by AI.", c1_time),
        ("CMP-0001", "Received", "Assigned", "Maintenance Head", "Assigned to electrician immediately.", ts(days_ago=0, hours_ago=5)),
        ("CMP-0002", None, "Received", "System", "Complaint submitted and classified by AI.", c2_time),
        ("CMP-0002", "Received", "Assigned", "Maintenance Head", "Assigned to electrical technician.", ts(days_ago=1, hours_ago=1)),
        ("CMP-0002", "Assigned", "In Progress", "Mr. Selvam", "Checking capacitor and fan bearing.", ts(days_ago=0, hours_ago=18)),
        ("CMP-0003", None, "Received", "System", "Complaint submitted and classified by AI.", c3_time),
        ("CMP-0003", "Received", "Assigned", "Maintenance Head", "Assigned to plumbing team.", ts(days_ago=3, hours_ago=2)),
        ("CMP-0003", "Assigned", "Fixed", "Mr. Ravi", "Replaced worn washer in the tap.", ts(days_ago=2, hours_ago=20)),
        ("CMP-0004", None, "Received", "System", "Complaint submitted and classified by AI.", c4_time),
        ("CMP-0004", "Received", "Fixed", "Ms. Lakshmi", "Emptied and sanitized all reading hall bins.", ts(days_ago=4, hours_ago=12)),
        ("CMP-0005", None, "Received", "System", "Complaint submitted and classified by AI.", c5_time),
        ("CMP-0005", "Received", "Assigned", "Maintenance Head", "Urgent glass replacement.", ts(days_ago=4, hours_ago=2)),
        ("CMP-0005", "Assigned", "Fixed", "Mr. Kumar", "Removed broken shards and fitted new glass pane.", ts(days_ago=4, hours_ago=0)),
        ("CMP-0006", None, "Received", "System", "Complaint submitted and classified by AI.", c6_time),
        ("CMP-0007", None, "Received", "System", "Complaint submitted; flagged for staff review.", c7_time),
        ("CMP-0008", None, "Received", "System", "Complaint submitted and classified by AI.", c8_time),
        ("CMP-0008", "Received", "Rejected", "Campus Admin Office", "Not approved under campus infrastructure policy.", ts(days_ago=7, hours_ago=10)),
    ]

    insert_hist_sql = _sql(
        """
        INSERT INTO status_history (complaint_id, old_status, new_status, changed_by, note, changed_at)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        use_pg,
    )
    for row in history_entries:
        cursor.execute(insert_hist_sql, row)

    feedback_entries = [
        ("CMP-0003", 5, "Tap leak stopped completely, fixed quickly!", ts(days_ago=2, hours_ago=15)),
        ("CMP-0005", 4, "Broken glass cleared safely on the same day.", ts(days_ago=3, hours_ago=20)),
    ]
    insert_fb_sql = _sql(
        "INSERT INTO feedback (complaint_id, rating, comment, submitted_at) VALUES (?, ?, ?, ?)",
        use_pg,
    )
    for fb in feedback_entries:
        cursor.execute(insert_fb_sql, fb)

    conn.commit()


def generate_next_complaint_id(conn):
    """Generate the next sequential complaint ID in CMP-XXXX format."""
    cursor = conn.cursor()
    cursor.execute("SELECT id FROM complaints")
    rows = cursor.fetchall()
    max_num = 0
    for row in rows:
        cid = row["id"]
        if cid and cid.startswith("CMP-"):
            part = cid.replace("CMP-", "")
            if part.isdigit():
                num = int(part)
                if num > max_num:
                    max_num = num
    return f"CMP-{max_num + 1:04d}"


def find_duplicate_complaints(location_text, category, days=14, db_path=None):
    """Find open complaints matching the same location and category within the last N days."""
    if not location_text or not category:
        return []

    cutoff_iso = (datetime.now() - timedelta(days=days)).isoformat(timespec="seconds")
    conn, use_pg = get_connection(db_path)
    try:
        cursor = conn.cursor()
        cursor.execute(
            _sql(
                """
                SELECT id, created_at, raw_message, ai_summary, status, urgency, location_text, category
                FROM complaints
                WHERE LOWER(TRIM(location_text)) = LOWER(TRIM(?))
                  AND LOWER(TRIM(category)) = LOWER(TRIM(?))
                  AND status NOT IN ('Fixed', 'Rejected')
                  AND created_at >= ?
                ORDER BY created_at DESC
                """,
                use_pg,
            ),
            (location_text, category, cutoff_iso),
        )
        return [dict(row) for row in cursor.fetchall()]
    finally:
        conn.close()


def create_complaint(data, db_path=None):
    """Save a new complaint and add its initial 'Received' status history entry."""
    conn, use_pg = get_connection(db_path)
    try:
        complaint_id = generate_next_complaint_id(conn)
        created_at = data.get("created_at") or datetime.now().isoformat(timespec="seconds")

        cursor = conn.cursor()
        cursor.execute(
            _sql(
                """
                INSERT INTO complaints (
                    id, created_at, student_name, contact, raw_message, image_path,
                    location_text, category, item, ai_location, urgency, department,
                    ai_summary, ai_confidence, needs_human_review, status,
                    assigned_to, sla_due_at, is_duplicate_of, is_sample
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                use_pg,
            ),
            (
                complaint_id,
                created_at,
                data.get("student_name") or "Anonymous",
                data.get("contact") or "",
                data.get("raw_message") or "",
                data.get("image_path") or "",
                data.get("location_text") or "",
                data.get("category") or "Needs Review",
                data.get("item") or "Unspecified",
                data.get("ai_location") or data.get("location_text") or "",
                data.get("urgency") or "Medium",
                data.get("department") or "Admin",
                data.get("ai_summary") or "",
                float(data.get("ai_confidence", 0.0)),
                int(data.get("needs_human_review", 0)),
                data.get("status") or "Received",
                data.get("assigned_to") or "",
                data.get("sla_due_at") or "",
                data.get("is_duplicate_of"),
                int(data.get("is_sample", 0)),
            ),
        )

        cursor.execute(
            _sql(
                """
                INSERT INTO status_history (complaint_id, old_status, new_status, changed_by, note, changed_at)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                use_pg,
            ),
            (
                complaint_id,
                None,
                "Received",
                "System",
                "Complaint submitted and logged.",
                created_at,
            ),
        )
        conn.commit()
        return complaint_id
    finally:
        conn.close()


def get_complaint_by_id(complaint_id, db_path=None):
    """Fetch a single complaint record by its ID, or return None if not found."""
    if not complaint_id:
        return None
    conn, use_pg = get_connection(db_path)
    try:
        cursor = conn.cursor()
        cursor.execute(
            _sql("SELECT * FROM complaints WHERE UPPER(TRIM(id)) = UPPER(TRIM(?))", use_pg),
            (complaint_id,),
        )
        row = cursor.fetchone()
        return dict(row) if row else None
    finally:
        conn.close()


def get_status_history(complaint_id, db_path=None):
    """Return all status timeline entries for a given complaint ID."""
    conn, use_pg = get_connection(db_path)
    try:
        cursor = conn.cursor()
        cursor.execute(
            _sql(
                """
                SELECT * FROM status_history
                WHERE UPPER(TRIM(complaint_id)) = UPPER(TRIM(?))
                ORDER BY changed_at ASC, id ASC
                """,
                use_pg,
            ),
            (complaint_id,),
        )
        return [dict(row) for row in cursor.fetchall()]
    finally:
        conn.close()


def get_feedback_for_complaint(complaint_id, db_path=None):
    """Return the latest feedback record for a complaint, or None if not submitted."""
    conn, use_pg = get_connection(db_path)
    try:
        cursor = conn.cursor()
        cursor.execute(
            _sql(
                """
                SELECT * FROM feedback
                WHERE UPPER(TRIM(complaint_id)) = UPPER(TRIM(?))
                ORDER BY submitted_at DESC, id DESC
                LIMIT 1
                """,
                use_pg,
            ),
            (complaint_id,),
        )
        row = cursor.fetchone()
        return dict(row) if row else None
    finally:
        conn.close()


def submit_feedback(complaint_id, rating, comment, db_path=None):
    """Save student feedback and reopen the complaint if the rating is 2 or below."""
    conn, use_pg = get_connection(db_path)
    now_iso = datetime.now().isoformat(timespec="seconds")
    try:
        cursor = conn.cursor()
        cursor.execute(
            _sql(
                """
                INSERT INTO feedback (complaint_id, rating, comment, submitted_at)
                VALUES (?, ?, ?, ?)
                """,
                use_pg,
            ),
            (complaint_id, int(rating), (comment or "").strip(), now_iso),
        )

        reopened = False
        if int(rating) <= 2:
            cursor.execute(
                _sql("SELECT status FROM complaints WHERE id = ?", use_pg),
                (complaint_id,),
            )
            row = cursor.fetchone()
            old_status = row["status"] if row else "Fixed"

            cursor.execute(
                _sql("UPDATE complaints SET status = ? WHERE id = ?", use_pg),
                ("In Progress", complaint_id),
            )
            cursor.execute(
                _sql(
                    """
                    INSERT INTO status_history (complaint_id, old_status, new_status, changed_by, note, changed_at)
                    VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    use_pg,
                ),
                (
                    complaint_id,
                    old_status,
                    "In Progress",
                    "System (Feedback Rule)",
                    "Reopened due to low rating",
                    now_iso,
                ),
            )
            reopened = True

        conn.commit()
        return reopened
    finally:
        conn.close()


def get_all_complaints(db_path=None):
    """Return all complaints from the database as a list of dictionaries."""
    conn, _ = get_connection(db_path)
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM complaints ORDER BY created_at DESC")
        return [dict(row) for row in cursor.fetchall()]
    finally:
        conn.close()


def update_complaint_by_staff(
    complaint_id,
    new_status,
    assigned_to,
    note,
    new_category,
    new_urgency,
    changed_by="Staff",
    db_path=None,
):
    """Update complaint details from the Staff Dashboard and log history & AI corrections."""
    conn, use_pg = get_connection(db_path)
    now_iso = datetime.now().isoformat(timespec="seconds")
    try:
        cursor = conn.cursor()
        cursor.execute(_sql("SELECT * FROM complaints WHERE id = ?", use_pg), (complaint_id,))
        current = cursor.fetchone()
        if not current:
            return False

        old_status = current["status"]
        old_category = current["category"]
        old_urgency = current["urgency"]
        old_assigned = current["assigned_to"] or ""

        if new_category and new_category != old_category:
            cursor.execute(
                _sql(
                    """
                    INSERT INTO ai_corrections (complaint_id, field, ai_value, corrected_value, corrected_at)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    use_pg,
                ),
                (complaint_id, "category", old_category, new_category, now_iso),
            )

        if new_urgency and new_urgency != old_urgency:
            cursor.execute(
                _sql(
                    """
                    INSERT INTO ai_corrections (complaint_id, field, ai_value, corrected_value, corrected_at)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    use_pg,
                ),
                (complaint_id, "urgency", old_urgency, new_urgency, now_iso),
            )

        cursor.execute(
            _sql(
                """
                UPDATE complaints
                SET status = ?, assigned_to = ?, category = ?, urgency = ?, needs_human_review = 0
                WHERE id = ?
                """,
                use_pg,
            ),
            (new_status, (assigned_to or "").strip(), new_category, new_urgency, complaint_id),
        )

        if new_status != old_status or (note and note.strip()) or (assigned_to or "").strip() != old_assigned:
            history_note = (note or "").strip()
            if not history_note:
                history_note = f"Updated by staff (Assigned: {assigned_to or 'Unassigned'})"
            cursor.execute(
                _sql(
                    """
                    INSERT INTO status_history (complaint_id, old_status, new_status, changed_by, note, changed_at)
                    VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    use_pg,
                ),
                (complaint_id, old_status, new_status, changed_by, history_note, now_iso),
            )

        conn.commit()
        return True
    finally:
        conn.close()


def get_quick_stats(db_path=None):
    """Calculate summary numbers for the home page and staff dashboard."""
    complaints = get_all_complaints(db_path)
    now = datetime.now()
    week_ago = now - timedelta(days=7)

    total = len(complaints)
    open_list = [c for c in complaints if c["status"] not in ("Fixed", "Rejected")]
    high_open = [c for c in open_list if c["urgency"] == "High"]

    overdue = []
    for c in open_list:
        sla_str = c.get("sla_due_at")
        if sla_str:
            try:
                if datetime.fromisoformat(sla_str) < now:
                    overdue.append(c)
            except ValueError:
                pass

    fixed_total = [c for c in complaints if c["status"] == "Fixed"]
    fixed_this_week = []
    for c in fixed_total:
        try:
            if datetime.fromisoformat(c["created_at"]) >= week_ago:
                fixed_this_week.append(c)
        except ValueError:
            pass

    return {
        "total": total,
        "open": len(open_list),
        "high_open": len(high_open),
        "overdue": len(overdue),
        "fixed_total": len(fixed_total),
        "fixed_this_week": len(fixed_this_week),
    }


def get_analytics_data(db_path=None):
    """Fetch complaints, status history, feedback, and AI corrections for analytics charts."""
    conn, _ = get_connection(db_path)
    try:
        cursor = conn.cursor()

        cursor.execute("SELECT * FROM complaints ORDER BY created_at ASC")
        complaints = [dict(r) for r in cursor.fetchall()]

        cursor.execute("SELECT * FROM status_history ORDER BY changed_at ASC")
        history = [dict(r) for r in cursor.fetchall()]

        cursor.execute("SELECT * FROM feedback ORDER BY submitted_at ASC")
        feedback = [dict(r) for r in cursor.fetchall()]

        cursor.execute("SELECT * FROM ai_corrections ORDER BY corrected_at ASC")
        corrections = [dict(r) for r in cursor.fetchall()]

        return {
            "complaints": complaints,
            "history": history,
            "feedback": feedback,
            "corrections": corrections,
        }
    finally:
        conn.close()


def authenticate_staff(username, password, db_path=None):
    """Verify a staff username and bcrypt-hashed password; return user dict or None."""
    if not username or not password:
        return None
    conn, use_pg = get_connection(db_path)
    try:
        cursor = conn.cursor()
        cursor.execute(
            _sql("SELECT * FROM staff_users WHERE LOWER(username) = LOWER(?)", use_pg),
            (username.strip(),),
        )
        row = cursor.fetchone()
        if not row:
            return None

        user = dict(row)
        stored_hash = user.get("password_hash", "").encode("utf-8")
        if bcrypt.checkpw(password.encode("utf-8"), stored_hash):
            user.pop("password_hash", None)
            return user
        return None
    finally:
        conn.close()


def create_staff_user(username, full_name, password, role="Staff", department="All", db_path=None):
    """Create a new staff account with a bcrypt-hashed password."""
    clean_user = (username or "").strip().lower()
    clean_name = (full_name or "").strip()
    if not clean_user or not clean_name or not password:
        return False, "Username, full name, and password are required."
    if len(password) < 6:
        return False, "Password must be at least 6 characters long."

    conn, use_pg = get_connection(db_path)
    now_iso = datetime.now().isoformat(timespec="seconds")
    try:
        cursor = conn.cursor()
        cursor.execute(
            _sql("SELECT id FROM staff_users WHERE LOWER(username) = LOWER(?)", use_pg),
            (clean_user,),
        )
        if cursor.fetchone():
            return False, f"Username '{clean_user}' already exists."

        pw_hash = bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")
        cursor.execute(
            _sql(
                """
                INSERT INTO staff_users (username, full_name, role, department, password_hash, created_at)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                use_pg,
            ),
            (clean_user, clean_name, role, department, pw_hash, now_iso),
        )
        conn.commit()
        return True, f"Staff account '{clean_user}' created successfully."
    finally:
        conn.close()


def list_staff_users(db_path=None):
    """Return all staff accounts without exposing password hashes."""
    conn, _ = get_connection(db_path)
    try:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT id, username, full_name, role, department, created_at FROM staff_users ORDER BY id ASC"
        )
        return [dict(row) for row in cursor.fetchall()]
    finally:
        conn.close()
