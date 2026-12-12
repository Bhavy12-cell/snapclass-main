import time

import streamlit as st

from src.database.config import supabase
from src.database.db import enroll_student_to_subject


@st.dialog("Quick Enrollment")
def auto_enroll_dialog(subject_code):
    student_id = st.session_state.student_data['student_id']

    # Subject dhoondo
    res = (
        supabase.table('subjects')
        .select('subject_id, name')
        .eq('subject_code', subject_code)
        .execute()
    )

    if not res.data:
        st.error('Subject Code not found!')
        if st.button('Close'):
            st.query_params.clear()
            st.rerun()
        return

    subject = res.data[0]

    # Check karo ki student pehle se enrolled to nahi
    check = (
        supabase.table('subject_students')
        .select('*')
        .eq('subject_id', subject['subject_id'])
        .eq('student_id', student_id)
        .execute()
    )

    if check.data:
        st.info('You are already enrolled!')
        if st.button('Got it!'):
            st.query_params.clear()
            st.rerun()
        return

    # Enrollment prompt
    st.markdown(f"Would you like to enroll in **{subject['name']}**?")

    col1, col2 = st.columns(2)

    with col1:
        if st.button('No thanks', use_container_width=True):
            st.query_params.clear()
            st.rerun()

    with col2:
        if st.button('Yes, enroll now!', type='primary', use_container_width=True):
            enroll_student_to_subject(student_id, subject['subject_id'])
            st.success('Joined successfully!')
            st.query_params.clear()
            time.sleep(2)
            st.rerun()