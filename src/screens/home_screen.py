import streamlit as st
from src.components.header import header_home
from src.components.footer import footer_home
from src.ui.base_layout import style_base_layout, hide_streamlit_elements


def home_screen():
    header_home()
    style_base_layout()
    hide_streamlit_elements()

    col1, col2, col3, col4 = st.columns([1, 1, 1, 1])

    with col2:
        with st.container(key="student_card"):
            st.header("I'm Student")
            st.image("assets/Student.png", width=120)
            if st.button('Student Portal', type="primary", icon=':material/arrow_outward:', icon_position="right"):
                st.session_state['login_type'] = 'student'
                st.rerun()

    with col3:
        with st.container(key="teacher_card"):
            st.header("I'm Teacher")
            st.image("assets/Teacher.png", width=145)
            if st.button('Teacher Portal', type="primary", icon=':material/arrow_outward:', icon_position="right"):
                st.session_state['login_type'] = 'teacher'
                st.rerun()

    footer_home()