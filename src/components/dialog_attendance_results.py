import streamlit as st

from src.database.db import create_attendance


@st.dialog("Attendance Reports")
def attendance_result_dialog(df, logs):
    st.write("Please review attendance before confirming..")
    st.dataframe(df, hide_index=True, width="stretch")

    col1, col2 = st.columns(2)

    with col1:
        if st.button("Discard", width="stretch"):
            st.session_state.voice_show_attendance_results = None
            st.rerun()

    with col2:
        if st.button("Confirm and save", width="stretch", type="primary"):
            try:
                create_attendance(logs)
            except Exception as e:
                st.error(f"Sync failed!! {e}")
            else:
                st.toast("Attendance Taken")
                st.session_state.attendance_images = []
                st.session_state.voice_show_attendance_results = None
                st.rerun()