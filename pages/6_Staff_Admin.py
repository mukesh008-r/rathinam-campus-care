"""
Page 6: Staff Admin.
Allows an Admin user (authenticated via bcrypt against staff_users)
to view existing staff accounts and create new staff logins securely.
"""

import pandas as pd
import streamlit as st

from core.database import authenticate_staff, create_staff_user, init_db, list_staff_users
from core.rules import DEPARTMENTS
from core.utils import render_footer, sanitize_text, setup_page

init_db()

setup_page(
    "Staff Account Admin",
    "Admin-only console to create and manage staff login accounts (passwords stored with bcrypt hashing).",
)

if "staff_user" not in st.session_state:
    st.session_state["staff_user"] = None

current_user = st.session_state["staff_user"]

# Require an authenticated Admin user
if not current_user or current_user.get("role") != "Admin":
    if current_user and current_user.get("role") != "Admin":
        st.warning(f"Signed in as `{current_user['username']}` (Role: {current_user['role']}). Only Admin accounts can create staff users.")
    else:
        st.info("Sign in with an Admin account (default username: `admin`, password from `STAFF_PASSWORD` / `staff123`).")

    with st.form("admin_login_form"):
        username = st.text_input("Admin Username", value="admin")
        password = st.text_input("Admin Password", type="password")
        submit_login = st.form_submit_button("Sign In as Admin", type="primary", width="stretch")

    if submit_login:
        user = authenticate_staff(sanitize_text(username), password)
        if user and user.get("role") == "Admin":
            st.session_state["staff_user"] = user
            st.rerun()
        elif user:
            st.error("Access denied: This account does not have the 'Admin' role.")
        else:
            st.error("Invalid username or password.")

    render_footer()
    st.stop()

with st.sidebar:
    st.success(f"Admin: **{current_user['full_name']}**")
    if st.button("Sign Out", key="admin_signout", width="stretch"):
        st.session_state["staff_user"] = None
        st.rerun()

col_list, col_form = st.columns([1.2, 1])

with col_list:
    st.subheader("Existing Staff Accounts")
    users = list_staff_users()
    if not users:
        st.info("No staff accounts found.")
    else:
        df_users = pd.DataFrame(users)[["id", "username", "full_name", "role", "department", "created_at"]]
        st.dataframe(df_users, width="stretch", hide_index=True)

with col_form:
    st.subheader("Create New Staff Account")
    with st.form("create_staff_form", clear_on_submit=True):
        new_username = st.text_input("Username", placeholder="e.g., murugan_elec")
        new_full_name = st.text_input("Full Name", placeholder="e.g., Mr. Murugan")
        new_password = st.text_input("Password (min 6 characters)", type="password")
        new_role = st.selectbox("Role", ["Staff", "Admin"])
        new_dept = st.selectbox("Department", ["All"] + DEPARTMENTS)
        create_btn = st.form_submit_button("Create Staff Account", type="primary", width="stretch")

    if create_btn:
        ok, msg = create_staff_user(
            username=sanitize_text(new_username),
            full_name=sanitize_text(new_full_name),
            password=new_password,
            role=new_role,
            department=new_dept,
        )
        if ok:
            st.success(msg)
            st.rerun()
        else:
            st.error(msg)

render_footer()
