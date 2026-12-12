from datetime import datetime

import pandas as pd
import streamlit as st

from src.database.config import supabase
from src.pipelines.voice_pipeline import process_bulk_audio


@st.dialog("Voice Attendance")
def voice_attendance_dialog(selected_subject_id):
    st.write(
        "Record audio of students saying 'I am present'. "
        "Then AI will recognize the students."
    )

    audio_data = st.audio_input("Record classroom audio")

    if not audio_data:
        return

    if not st.button("Analyze Attendance", type="primary", width="stretch"):
        return

    with st.spinner("Analyzing voices..."):
        # 1) Students enrolled in this subject
        enrolled_res = (
            supabase.table("subject_students")
            .select("*, students(*)")
            .eq("subject_id", selected_subject_id)
            .execute()
        )
        enrolled_students = enrolled_res.data

        if not enrolled_students:
            st.warning("No students enrolled in this course")
            return

        # 2) Only students who have a registered voice profile can be matched
        candidates_dict = {
            s["students"]["student_id"]: s["students"]["voice_embedding"]
            for s in enrolled_students
            if s.get("students") and s["students"].get("voice_embedding")
        }

        if not candidates_dict:
            st.error("No enrolled students have voice profiles registered")
            return

        # 3) Run the voice pipeline on the recording
        audio_bytes = audio_data.getvalue()
        detected_scores = process_bulk_audio(audio_bytes, candidates_dict)

        # 4) Build the result table + the rows we will save
        results, attendance_to_log = [], []
        current_timestamp = datetime.now().strftime("%Y-%m-%dT%H:%M:%S")

        for node in enrolled_students:
            student = node.get("students") or {}
            student_id = student.get("student_id", node.get("student_id"))

            score = detected_scores.get(student_id, 0.0)
            is_present = bool(score > 0)

            results.append({
                "Name": student.get("name", "-"),
                "ID": student_id,
                "Score": round(score, 3) if is_present else "-",
                "Status": "Present" if is_present else "Absent",
            })

            attendance_to_log.append({
                "student_id": student_id,
                "subject_id": selected_subject_id,
                "timestamp": current_timestamp,
                "is_present": is_present,
            })

    # A dialog can't open another dialog, so hand the results to the main
    # screen (it shows the review dialog after this one closes).
    st.session_state.voice_attendance_results = (
        pd.DataFrame(results),
        attendance_to_log,
    )
    st.rerun()