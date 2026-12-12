import time
from html import escape

import numpy as np
import streamlit as st
from PIL import Image

from src.ui.base_layout import style_background_dashboard, style_base_layout
from src.components.header import header_dashboard
from src.components.footer import footer_dashboard

from src.pipelines.face_pipeline import (
    predict_attendance,
    get_face_embeddings,
    train_classifier
)

from src.components.dialog_enroll import enroll_dialog
from src.components.subject_card import subject_card
from src.pipelines.voice_pipeline import get_voice_embedding

from src.database.db import (
    get_all_students,
    create_student,
    get_student_subjects,
    get_student_attendance,
    unenroll_student_to_subject,
)


STUDENT_DASHBOARD_CSS = """
<style>

@import url('https://fonts.googleapis.com/css2?family=Climate+Crisis&family=Outfit:wght@400;500;600;700&display=swap');

.stApp {
    background-color: #E0E3FF !important;
}

/* Climate Crisis has only ONE weight (400). Streamlit headings are bold by
   default, so the browser fakes a bold version and the letters turn blurry.
   Forcing weight 400 and disabling font synthesis keeps them sharp. */
[data-testid="stMarkdownContainer"] h1,
[data-testid="stMarkdownContainer"] h2,
[data-testid="stMarkdownContainer"] h3,
[data-testid="stHeading"] h1,
[data-testid="stHeading"] h2,
[data-testid="stHeading"] h3 {
    font-family: 'Climate Crisis', sans-serif !important;
    font-weight: 400 !important;
    font-synthesis: none !important;
    letter-spacing: 1px !important;
    -webkit-font-smoothing: antialiased;
    -moz-osx-font-smoothing: grayscale;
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

/* Enroll button = Purple */
button[kind="primary"],
button[kind="primary"]:hover {
    background-color: #5865F2 !important;
}

/* Unenroll button = light, text style */
div.stButton > button[kind="tertiary"],
div.stButton > button[data-testid="stBaseButton-tertiary"] {
    background-color: transparent !important;
    color: #e83e9f !important;
}

</style>
"""


def logout_student():
    for key in ("student_data", "user_role", "is_logged_in"):
        st.session_state.pop(key, None)
    st.session_state["login_type"] = None


def student_dashboard():

    st.markdown(STUDENT_DASHBOARD_CSS, unsafe_allow_html=True)

    student_data = st.session_state.student_data
    student_id = student_data["student_id"]

    # HEADER: logo on the left, welcome + logout on the right
    c1, c2 = st.columns([1, 1], vertical_alignment="center", gap="large")

    with c1:
        header_dashboard()

    with c2:
        # Inline style, because the .welcome-title CSS only exists on the teacher screen
        st.markdown(
            '<div style="font-family:Outfit, sans-serif; font-size:26px; '
            'font-weight:700; color:#151827; margin-bottom:10px;">'
            f'Welcome, {escape(str(student_data["name"]))}</div>',
            unsafe_allow_html=True
        )

        if st.button("Logout", key="student_logout_btn"):
            logout_student()
            st.rerun()

    st.write("")

    col1, col2 = st.columns(2, vertical_alignment="center")

    with col1:
        st.subheader("Your Enrolled Subjects")

    with col2:
        if st.button(
            "Enroll in Subject",
            type="primary",
            width="stretch",
            key="enroll_subject_btn"
        ):
            enroll_dialog()

    st.divider()

    with st.spinner("Loading your enrolled subjects..."):
        subjects = get_student_subjects(student_id)
        logs = get_student_attendance(student_id)

    # Count total / attended classes for each subject in one pass
    stats_map = {}

    for log in logs:
        entry = stats_map.setdefault(
            log.get("subject_id"), {"total": 0, "attended": 0}
        )
        entry["total"] += 1

        if log.get("is_present"):
            entry["attended"] += 1

    if subjects:

        cols = st.columns(2)

        for i, sub in enumerate(subjects):

            sid = sub["subject_id"]
            stats = stats_map.get(sid, {"total": 0, "attended": 0})

            percent = (
                round(stats["attended"] * 100 / stats["total"])
                if stats["total"] else 0
            )

            # Default args bind this loop's subject to the callback
            def unenroll_btn(sid=sid, name=sub["name"]):
                if st.button(
                    "Unenroll from this course",
                    key=f"unenroll_{sid}",
                    type="tertiary",
                    width="stretch",
                    icon=":material/logout:"
                ):
                    unenroll_student_to_subject(student_id, sid)
                    st.toast(f"Unenrolled from {name}")
                    st.rerun()

            with cols[i % 2]:

                subject_card(
                    name=sub["name"],
                    code=sub["subject_code"],
                    section=sub["section"],
                    stats=[
                        ("📚", "Total", stats["total"]),
                        ("✅", "Attended", stats["attended"]),
                        ("📊", "Attendance", f"{percent}%"),
                    ],
                    footer_callback=unenroll_btn
                )

    else:
        st.info(
            "You are not enrolled in any subject yet. "
            "Click 'Enroll in Subject' above."
        )

    footer_dashboard()


def student_screen():

    style_background_dashboard()
    style_base_layout()

    # If student is already logged in
    if "student_data" in st.session_state:
        student_dashboard()
        return

    c1, c2 = st.columns(
        2,
        vertical_alignment="center",
        gap="large"
    )

    with c1:
        header_dashboard()

    with c2:
        if st.button(
            "Go Back to Home",
            type="secondary",
            key="student_back_btn"
        ):
            st.session_state["login_type"] = None
            st.rerun()

    st.space()

    st.header(
        "Login using Face ID",
        text_alignment="center"
    )

    st.space()

    show_registration = False

    # ---------------- FACE CAMERA ----------------

    photo_source = st.camera_input(
        "Position your face in the center",
        key="face_camera"
    )

    if photo_source:

        # convert("RGB") avoids problems with RGBA / grayscale images
        img = np.array(Image.open(photo_source).convert("RGB"))

        with st.spinner("AI is scanning..."):
            detected, all_ids, num_faces = predict_attendance(img)

        # No face
        if num_faces == 0:

            st.warning("Face not Found!")

        # Multiple faces
        elif num_faces > 1:

            st.warning("Multiple Faces Found")

        # Single face
        else:

            student = None

            if detected:

                student_id = list(detected.keys())[0]

                all_students = get_all_students()

                # str() on both sides so int/str ids still match
                student = next(
                    (
                        s for s in all_students
                        if str(s["student_id"]) == str(student_id)
                    ),
                    None
                )

            if student:

                st.session_state.is_logged_in = True
                st.session_state.user_role = "student"
                st.session_state.student_data = student

                st.toast(f'Welcome Back, {student["name"]}!!')

                time.sleep(1)
                st.rerun()

            else:

                st.info(
                    "Face not recognized! "
                    "You might be a new student!"
                )

                show_registration = True

        # ---------------- REGISTRATION ----------------

        if show_registration:

            with st.container(border=True):

                st.header("Register New Profile")

                new_name = st.text_input(
                    "Enter your name",
                    placeholder="E.g. Bhavya Gupta"
                )

                st.subheader("Optional: Voice Enrollment")

                st.info(
                    "Enroll your voice for voice-only attendance."
                )

                audio_data = st.audio_input(
                    "Record a short phrase like "
                    "'I am present, My name is Akash.'"
                )

                if st.button(
                    "Create Account",
                    type="primary"
                ):

                    new_name = (new_name or "").strip()

                    if new_name:

                        with st.spinner("Creating profile..."):

                            encodings = get_face_embeddings(img)

                            if encodings:

                                face_emb = encodings[0].tolist()

                                voice_emb = None

                                if audio_data:
                                    voice_emb = get_voice_embedding(
                                        audio_data.read()
                                    )

                                response_data = create_student(
                                    new_name,
                                    face_embedding=face_emb,
                                    voice_embedding=voice_emb
                                )

                                if response_data:

                                    train_classifier()

                                    student = response_data[0]

                                    st.session_state.is_logged_in = True
                                    st.session_state.user_role = "student"
                                    st.session_state.student_data = student

                                    st.toast(
                                        f"Profile Created!! Hi {new_name}!"
                                    )

                                    time.sleep(1)
                                    st.rerun()

                                else:

                                    st.error(
                                        "Could not create your profile. "
                                        "Please try again."
                                    )

                            else:

                                st.error(
                                    "Couldn't capture your facial "
                                    "features for registration."
                                )

                    else:

                        st.warning(
                            "Please enter your name!"
                        )

    footer_dashboard()