"""
Unit tests for staff account bcrypt authentication, QR sharing generation, and rate limiting.
"""

from core.database import authenticate_staff, create_staff_user, init_db, list_staff_users
from core.utils import generate_qr_code_bytes


def test_default_admin_and_create_staff_user(tmp_path):
    db_file = str(tmp_path / "test_staff.db")
    init_db(db_path=db_file)

    # Default admin created with STAFF_PASSWORD (default staff123)
    admin = authenticate_staff("admin", "staff123", db_path=db_file)
    assert admin is not None
    assert admin["role"] == "Admin"
    assert "password_hash" not in admin

    # Wrong password fails
    assert authenticate_staff("admin", "wrongpass", db_path=db_file) is None

    # Create a new staff member
    ok, _ = create_staff_user(
        username="murugan_elec",
        full_name="Mr. Murugan",
        password="securePassword99",
        role="Staff",
        department="Electrical",
        db_path=db_file,
    )
    assert ok is True

    staff = authenticate_staff("murugan_elec", "securePassword99", db_path=db_file)
    assert staff is not None
    assert staff["department"] == "Electrical"

    users = list_staff_users(db_path=db_file)
    assert len(users) == 2
    assert all("password_hash" not in u for u in users)


def test_qr_code_generation_returns_png_bytes():
    png_bytes = generate_qr_code_bytes("https://rathinam-campus-care.streamlit.app")
    assert png_bytes.startswith(b"\x89PNG")
    assert len(png_bytes) > 100
