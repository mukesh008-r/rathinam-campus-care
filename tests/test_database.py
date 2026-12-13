"""
Unit tests for core/database.py.
Tests automatic seeding, 14-day duplicate complaint detection, and low-rating auto-reopen.
"""

from datetime import datetime, timedelta

from core.database import (
    create_complaint,
    find_duplicate_complaints,
    get_complaint_by_id,
    get_status_history,
    init_db,
    submit_feedback,
)


def test_init_db_seeds_8_sample_complaints(tmp_path):
    db_file = str(tmp_path / "test_campus.db")
    init_db(db_path=db_file)

    first = get_complaint_by_id("CMP-0001", db_path=db_file)
    eighth = get_complaint_by_id("CMP-0008", db_path=db_file)
    assert first is not None
    assert eighth is not None
    assert first["is_sample"] == 1
    assert eighth["is_sample"] == 1


def test_duplicate_detection_matches_open_within_14_days(tmp_path):
    db_file = str(tmp_path / "test_dup.db")
    init_db(db_path=db_file)

    # Create a fresh open complaint in Block B / Maintenance
    recent_iso = (datetime.now() - timedelta(days=2)).isoformat(timespec="seconds")
    cid = create_complaint(
        {
            "created_at": recent_iso,
            "location_text": "Block B",
            "category": "Maintenance",
            "item": "Projector",
            "urgency": "Medium",
            "department": "Electrical",
            "ai_summary": "Block B projector not turning on.",
            "status": "Received",
        },
        db_path=db_file,
    )

    matches = find_duplicate_complaints("Block B", "Maintenance", days=14, db_path=db_file)
    assert any(m["id"] == cid for m in matches)


def test_duplicate_detection_ignores_fixed_and_old_complaints(tmp_path):
    db_file = str(tmp_path / "test_dup_ignore.db")
    init_db(db_path=db_file)

    # Fixed complaint should NOT be flagged as duplicate
    create_complaint(
        {
            "created_at": datetime.now().isoformat(timespec="seconds"),
            "location_text": "Ground",
            "category": "Cleaning",
            "item": "Litter",
            "status": "Fixed",
        },
        db_path=db_file,
    )
    # Old open complaint (>14 days ago) should NOT be flagged as duplicate
    old_iso = (datetime.now() - timedelta(days=20)).isoformat(timespec="seconds")
    create_complaint(
        {
            "created_at": old_iso,
            "location_text": "Parking",
            "category": "Damage",
            "item": "Signboard",
            "status": "Received",
        },
        db_path=db_file,
    )

    assert find_duplicate_complaints("Ground", "Cleaning", days=14, db_path=db_file) == []
    assert find_duplicate_complaints("Parking", "Damage", days=14, db_path=db_file) == []


def test_low_rating_feedback_reopens_fixed_complaint(tmp_path):
    db_file = str(tmp_path / "test_feedback.db")
    init_db(db_path=db_file)

    # CMP-0004 is seeded as Fixed with no feedback yet
    reopened = submit_feedback("CMP-0004", rating=2, comment="Still dirty near back row.", db_path=db_file)
    assert reopened is True

    updated = get_complaint_by_id("CMP-0004", db_path=db_file)
    assert updated["status"] == "In Progress"

    history = get_status_history("CMP-0004", db_path=db_file)
    assert history[-1]["new_status"] == "In Progress"
    assert history[-1]["note"] == "Reopened due to low rating"
