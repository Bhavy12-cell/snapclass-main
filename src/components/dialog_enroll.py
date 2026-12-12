import time

import streamlit as st

from src.database.config import supabase
from src.database.db import enroll_student_to_subject


@st.dialog("Enroll in Subjects")
def enroll_dialog():
    st.write("Enter the subject code provided by your teacher to enroll")
    join_code = st.text_input("Subject Code", placeholder="Eg. CS101")

    if st.button("Enroll Now", type="primary", width="stretch"):

        join_code = (join_code or "").strip()

        if not join_code:
            st.warning("Please enter a subject code")
            return

        try:
            res = supabase.table("subjects").select(
                "subject_id, name, subject_code"
            ).eq("subject_code", join_code).execute()

            if not res.data:
                st.error("Subject code not found")
                return

            subject = res.data[0]
            student_id = st.session_state.student_data["student_id"]

            check = supabase.table("subject_students").select("*").eq(
                "subject_id", subject["subject_id"]
            ).eq("student_id", student_id).execute()

            if check.data:
                st.warning("You are already enrolled in this subject")
                return

            enroll_student_to_subject(student_id, subject["subject_id"])

        except Exception as e:
            st.error(f"Error: {e}")
            return

        st.success(f"Successfully enrolled in {subject['name']}")
        time.sleep(1)
        st.rerun()