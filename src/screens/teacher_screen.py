import time
from datetime import datetime
from html import escape

import numpy as np
import pandas as pd
import streamlit as st
from PIL import Image

from src.ui.base_layout import style_background_dashboard
from src.components.header import header_dashboard
from src.components.footer import footer_dashboard
from src.components.dialog_create_subject import create_subject_dialog
from src.components.dialog_share_subject import share_subject_dialog
from src.components.dialog_add_photo import add_photos_dialog
from src.components.dialog_attendance_results import attendance_result_dialog
from src.components.dialog_voice_attendance import voice_attendance_dialog

from src.pipelines.face_pipeline import predict_attendance
from src.database.config import supabase
from src.database.db import (
    check_teacher_exists,
    create_teacher,
    teacher_login,
    get_teacher_subjects,
    get_attendance_for_teacher,
)


SCREEN_CSS = """
<style>

@import url('https://fonts.googleapis.com/css2?family=Climate+Crisis&family=Outfit:wght@400;500;600;700&display=swap');

.stApp {
    background-color: #E0E3FF !important;
}

[data-testid="stMarkdownContainer"] h1,
[data-testid="stMarkdownContainer"] h2,
[data-testid="stMarkdownContainer"] h3 {
    font-family: 'Climate Crisis', sans-serif !important;
}

.section-title {
    font-family: 'Climate Crisis', sans-serif !important;
    font-size: 30px !important;
    color: #151827 !important;
    text-align: left !important;
    margin-top: 20px !important;
    margin-bottom: 15px !important;
}

div.stButton > button {
    font-family: 'Outfit', sans-serif !important;
    background-color: #e83e9f !important;
    color: white !important;
    border: none !important;
    border-radius: 30px !important;
    padding: 10px 22px !important;
    font-size: 15px !important;
    font-weight: 600 !important;
}

div.stButton > button:hover {
    background-color: #d82d8d !important;
    color: white !important;
}

div.stButton > button span:not([data-testid="stIconMaterial"]) {
    font-family: 'Outfit', sans-serif !important;
}

/* Keep Streamlit's icon font so icons don't turn into text */
div.stButton > button [data-testid="stIconMaterial"] {
    font-family: "Material Symbols Rounded" !important;
}

/* Register button = Purple */
button[kind="primary"] {
    background-color: #5865F2 !important;
}

button[kind="primary"]:hover {
    background-color: #5865F2 !important;
}

/* Dashboard tabs: inactive = black pill, active = purple pill */
.st-key-teacher_tabs div.stButton > button {
    background-color: #000000 !important;
    color: white !important;
    border-radius: 30px !important;
    padding: 8px 18px !important;
    font-size: 14px !important;
}

.st-key-teacher_tabs div.stButton > button:hover {
    background-color: #222222 !important;
}

.st-key-teacher_tabs div.stButton > button[kind="primary"],
.st-key-teacher_tabs div.stButton > button[data-testid="stBaseButton-primary"] {
    background-color: #5865F2 !important;
}

/* Welcome text next to the logo */
.welcome-title {
    font-family: 'Outfit', sans-serif !important;
    font-size: 26px !important;
    font-weight: 700 !important;
    color: #151827 !important;
    margin: 0 0 10px 0 !important;
}

</style>
"""


# ---------------------------------------------------------------------------
# Auth helpers
# ---------------------------------------------------------------------------

def register_teacher(teacher_username, teacher_name, teacher_pass, teacher_pass_confirm):

    teacher_username = (teacher_username or "").strip()
    teacher_name = (teacher_name or "").strip()

    if not teacher_username or not teacher_name or not teacher_pass or not teacher_pass_confirm:
        return False, "All fields are required!!"

    if teacher_pass != teacher_pass_confirm:
        return False, "Password doesn't match"

    if check_teacher_exists(teacher_username):
        return False, "Username already taken"

    try:
        create_teacher(teacher_username, teacher_pass, teacher_name)
        return True, "Successfully Created! Login Now"

    except Exception:
        return False, "Unexpected Error!!"


def login_teacher(username, password):

    username = (username or "").strip()

    if not username or not password:
        return False

    teacher = teacher_login(username, password)

    if teacher:
        st.session_state.user_role = "teacher"
        st.session_state.teacher_data = teacher
        st.session_state.is_logged_in = True
        return True

    return False


def logout_teacher():
    for key in ("teacher_data", "user_role", "is_logged_in", "attendance_images"):
        st.session_state.pop(key, None)
    st.session_state.teacher_login_type = "login"


# ---------------------------------------------------------------------------
# Attendance helpers
# ---------------------------------------------------------------------------

def run_face_analysis(subject_id):
    """Scan every uploaded photo and compare against the enrolled students.

    Returns (results, attendance_to_log), or None if nobody is enrolled.
    """
    # 1) Find every student that appears in any photo
    all_detected = {}  # {student_id: ["Photo 1", "Photo 3", ...]}

    for idx, img in enumerate(st.session_state.attendance_images):
        # The list may hold PIL images or uploaded files, so handle both
        if not isinstance(img, Image.Image):
            img.seek(0)
            img = Image.open(img)

        img_np = np.array(img.convert("RGB"))

        detected, _, _ = predict_attendance(img_np)

        if detected:
            for sid in detected.keys():
                all_detected.setdefault(int(sid), []).append(f"Photo {idx + 1}")

    # 2) Fetch the students enrolled in this subject (once, not per face)
    enrolled_res = (
        supabase.table("subject_students")
        .select("*, students(*)")
        .eq("subject_id", subject_id)
        .execute()
    )
    enrolled_students = enrolled_res.data

    if not enrolled_students:
        return None

    # 3) Build the result table + the rows we will save
    results, attendance_to_log = [], []
    current_timestamp = datetime.now().strftime("%Y-%m-%dT%H:%M:%S")

    for row in enrolled_students:
        student = row.get("students") or {}
        student_id = int(student.get("student_id", row.get("student_id")))
        seen_in = all_detected.get(student_id, [])
        is_present = bool(seen_in)

        results.append({
            "Student ID": student_id,
            "Name": student.get("name", "-"),
            "Status": "Present" if is_present else "Absent",
            "Seen in": ", ".join(seen_in) if seen_in else "-",
        })

        attendance_to_log.append({
            "student_id": student_id,
            "subject_id": subject_id,
            "timestamp": current_timestamp,
            "is_present": is_present,
        })

    return results, attendance_to_log


def render_attendance_records(teacher_id):
    """Show one row per attendance session (same subject + same timestamp)."""
    records = get_attendance_for_teacher(teacher_id)

    if not records:
        st.info("No attendance records yet.")
        return

    data = []

    for r in records:
        ts = r.get("timestamp")
        subject = r.get("subjects") or {}

        try:
            pretty_time = datetime.fromisoformat(ts).strftime("%Y-%m-%d %I:%M %p") if ts else "N/A"
        except ValueError:
            pretty_time = str(ts)

        data.append({
            "ts_group": str(ts)[:19] if ts else "",
            "Time": pretty_time,
            "Subject": subject.get("name", "-"),
            "Subject Code": subject.get("subject_code", "-"),
            "is_present": bool(r.get("is_present", False)),
        })

    df = pd.DataFrame(data)

    summary = (
        df.groupby(["ts_group", "Time", "Subject", "Subject Code"], as_index=False)
        .agg(
            Present_Count=("is_present", "sum"),
            Total_Count=("is_present", "count"),
        )
    )

    summary["Attendance"] = (
        "✅ "
        + summary["Present_Count"].astype(str)
        + " / "
        + summary["Total_Count"].astype(str)
        + " students"
    )

    display_df = (
        summary.sort_values(by="ts_group", ascending=False)
        [["Time", "Subject", "Subject Code", "Attendance"]]
    )

    st.dataframe(display_df, hide_index=True, width="stretch")


def subject_card(name, code, section, stats=None, footer_callback=None):
    # No leading spaces / blank lines inside the HTML, otherwise Streamlit's
    # markdown treats it as a code block.
    html = (
        '<div style="background:white; padding:22px 25px; border-radius:20px; '
        'border:1px solid #cfd3ff; margin-bottom:12px; font-family:Outfit, sans-serif;">'
        f'<div style="color:#1e293b; font-size:1.35rem; font-weight:700; margin-bottom:12px;">'
        f'{escape(str(name))}</div>'
        '<div style="color:#64748b; font-size:0.95rem; margin-bottom:12px;">Code : '
        '<span style="background:#E0E3FF; color:#5865F2; padding:2px 10px; '
        f'border-radius:6px; font-weight:600;">{escape(str(code))}</span>'
        f' &nbsp;|&nbsp; Section : {escape(str(section))}</div>'
    )

    if stats:
        html += '<div style="display:flex; gap:8px; flex-wrap:wrap;">'

        for icon, label, value in stats:
            html += (
                '<div style="background:rgba(235,69,158,0.10); color:#1e293b; '
                'padding:5px 12px; border-radius:12px; font-size:0.85rem;">'
                f'{icon} <b>{value}</b> {escape(str(label)).capitalize()}</div>'
            )

        html += "</div>"

    html += "</div>"

    st.markdown(html, unsafe_allow_html=True)

    if footer_callback:
        footer_callback()


# ---------------------------------------------------------------------------
# Dashboard
# ---------------------------------------------------------------------------

def teacher_dashboard():

    teacher_data = st.session_state.teacher_data

    # HEADER: logo on the left, welcome + logout on the right
    c1, c2 = st.columns([1, 1], vertical_alignment="center", gap="large")

    with c1:
        header_dashboard()

    with c2:
        st.markdown(
            f'<div class="welcome-title">Welcome, {escape(str(teacher_data["name"]))}</div>',
            unsafe_allow_html=True
        )
        if st.button("Logout", key="teacher_logout_btn"):
            logout_teacher()
            st.rerun()

    st.write("")

    if "current_teacher_tab" not in st.session_state:
        st.session_state.current_teacher_tab = "take_attendance"

    current_tab = st.session_state.current_teacher_tab

    tabs = [
        ("take_attendance", "Take Attendance", ":material/ar_on_you:"),
        ("manage_subjects", "Manage Subjects", ":material/book_ribbon:"),
        ("attendance_records", "Attendance Records", ":material/cards_stack:"),
    ]

    with st.container(key="teacher_tabs"):
        for col, (tab_key, label, icon) in zip(st.columns(3), tabs):
            with col:
                if st.button(
                    label,
                    type="primary" if current_tab == tab_key else "secondary",
                    width="stretch",
                    icon=icon,
                    key=f"teacher_tab_{tab_key}"
                ):
                    st.session_state.current_teacher_tab = tab_key
                    st.rerun()

    st.divider()

    # ------------------------------------------------------------------
    # TAB: TAKE ATTENDANCE
    # ------------------------------------------------------------------
    if current_tab == "take_attendance":
        teacher_id = st.session_state.teacher_data["teacher_id"]

        if "attendance_images" not in st.session_state:
            st.session_state.attendance_images = []

        subjects = get_teacher_subjects(teacher_id)

        if not subjects:
            st.warning("You haven't created any subjects yet! Please create one to begin.")
            footer_dashboard()
            return

        subject_options = {
            f"{s['name']} - {s['subject_code']}": s["subject_id"] for s in subjects
        }

        col1, col2, col3 = st.columns([3, 1, 1], vertical_alignment="bottom")

        with col1:
            selected_subject_label = st.selectbox(
                "Select Subject",
                options=list(subject_options.keys()),
            )
            selected_subject_id = subject_options[selected_subject_label]

        with col2:
            if st.button(
                "Add Photos",
                type="primary",
                icon=":material/photo_prints:",
                width="stretch",
            ):
                add_photos_dialog()

        with col3:
            if st.button(
                "Use Voice Attendance",
                type="primary",
                icon=":material/mic:",
                width="stretch",
                key="voice_attendance_btn",
            ):
                voice_attendance_dialog(selected_subject_id)

        st.divider()

        if st.session_state.attendance_images:
            st.header("Added Photos")

            # Gallery
            gallery_cols = st.columns(4)
            for idx, img in enumerate(st.session_state.attendance_images):
                with gallery_cols[idx % 4]:
                    st.image(img, width="stretch", caption=f"Photo {idx + 1}")

            # Actions (outside the gallery loop so they render only once)
            a1, a2 = st.columns(2)

            with a1:
                if st.button(
                    "Clear all photos",
                    width="stretch",
                    type="tertiary",
                    icon=":material/delete:",
                    key="clear_photos_btn",
                ):
                    st.session_state.attendance_images = []
                    st.rerun()

            with a2:
                if st.button(
                    "Run Face Analysis",
                    width="stretch",
                    type="secondary",
                    icon=":material/analytics:",
                    key="run_analysis_btn",
                ):
                    with st.spinner("Deep scanning classroom photos..."):
                        analysis = run_face_analysis(selected_subject_id)

                    if analysis is None:
                        st.warning("No students enrolled in this course")
                    else:
                        results, attendance_to_log = analysis
                        attendance_result_dialog(pd.DataFrame(results), attendance_to_log)
        else:
            st.info("No photos yet. Click 'Add Photos' to upload or capture class photos.")

    # ------------------------------------------------------------------
    # TAB: MANAGE SUBJECTS
    # ------------------------------------------------------------------
    elif current_tab == "manage_subjects":
        teacher_id = st.session_state.teacher_data["teacher_id"]

        col1, col2 = st.columns(2, vertical_alignment="center")

        with col1:
            st.subheader("Manage Subjects")

        with col2:
            if st.button("Create New Subject", width="stretch", key="create_subject_btn"):
                create_subject_dialog(teacher_id)

        # LIST ALL SUBJECTS
        subjects = get_teacher_subjects(teacher_id)

        if subjects:
            for sub in subjects:
                stats = [
                    ("👥", "students", sub.get("total_students", 0)),
                    ("🕐", "classes", sub.get("total_classes", 0)),
                ]

                def share_btn(sub=sub):
                    if st.button(
                        f"Share Code: {sub['name']}",
                        key=f"share_{sub['subject_code']}",
                        icon=":material/share:"
                    ):
                        share_subject_dialog(sub["name"], sub["subject_code"])

                subject_card(
                    name=sub["name"],
                    code=sub["subject_code"],
                    section=sub["section"],
                    stats=stats,
                    footer_callback=share_btn
                )
        else:
            st.info("No subjects found. Create one above.")

    # ------------------------------------------------------------------
    # TAB: ATTENDANCE RECORDS
    # ------------------------------------------------------------------
    elif current_tab == "attendance_records":
        teacher_id = st.session_state.teacher_data["teacher_id"]

        st.subheader("Attendance Records")
        render_attendance_records(teacher_id)

    footer_dashboard()


# ---------------------------------------------------------------------------
# Screen entry point
# ---------------------------------------------------------------------------

def teacher_screen():

    style_background_dashboard()

    if "teacher_login_type" not in st.session_state:
        st.session_state.teacher_login_type = "login"

    # Styling for both the login screens and the dashboard
    st.markdown(SCREEN_CSS, unsafe_allow_html=True)

    # Already logged in -> show dashboard
    if "teacher_data" in st.session_state:
        teacher_dashboard()
        return

    # HEADER
    c1, c2 = st.columns(
        [1, 1],
        vertical_alignment="center",
        gap="large"
    )

    with c1:
        header_dashboard()

    with c2:
        if st.button(
            "Go back to Home",
            type="secondary",
            key="loginbackbtn"
        ):
            st.session_state["login_type"] = None
            st.session_state["teacher_login_type"] = "login"
            st.rerun()

    # =========================
    # LOGIN SCREEN
    # =========================
    if st.session_state.teacher_login_type == "login":

        st.markdown(
            '<div class="section-title">Login using password</div>',
            unsafe_allow_html=True
        )

        teacher_username = st.text_input(
            "Enter username",
            placeholder="Bhavya",
            key="login_username"
        )

        teacher_pass = st.text_input(
            "Enter password",
            type="password",
            placeholder="Enter your password",
            key="login_password"
        )

        st.divider()

        btnc1, btnc2 = st.columns(2)

        with btnc1:
            if st.button(
                "Login",
                width="stretch",
                key="login_btn"
            ):
                if login_teacher(teacher_username, teacher_pass):
                    st.success("Welcome back! 👋")
                    time.sleep(1)
                    st.rerun()
                else:
                    st.error("Invalid username or password")

        with btnc2:
            if st.button(
                "Register now",
                type="primary",
                width="stretch",
                key="register_btn"
            ):
                st.session_state.teacher_login_type = "register"
                st.rerun()

        footer_dashboard()

    # =========================
    # REGISTER SCREEN
    # =========================
    elif st.session_state.teacher_login_type == "register":

        st.markdown(
            '<div class="section-title">Register your teacher profile</div>',
            unsafe_allow_html=True
        )

        teacher_username = st.text_input(
            "Enter username",
            placeholder="Bhavya",
            key="register_username"
        )

        teacher_name = st.text_input(
            "Enter name",
            placeholder="Bhavya Gupta",
            key="register_name"
        )

        teacher_pass = st.text_input(
            "Enter password",
            type="password",
            placeholder="Enter your password",
            key="register_password"
        )

        teacher_pass_confirm = st.text_input(
            "Confirm password",
            type="password",
            placeholder="Confirm your password",
            key="register_password_confirm"
        )

        st.divider()

        btnc1, btnc2 = st.columns(2)

        with btnc1:
            if st.button(
                "Back to Login",
                width="stretch",
                key="back_login_btn"
            ):
                st.session_state.teacher_login_type = "login"
                st.rerun()

        with btnc2:
            if st.button(
                "Register",
                type="primary",
                width="stretch",
                key="register_submit_btn"
            ):
                success, message = register_teacher(
                    teacher_username,
                    teacher_name,
                    teacher_pass,
                    teacher_pass_confirm
                )

                if success:
                    st.success(message)
                    time.sleep(2)
                    st.session_state.teacher_login_type = "login"
                    st.rerun()
                else:
                    st.error(message)

        footer_dashboard()