import streamlit as st
import os
import base64


def header_home():
    logo_path = os.path.join("assets", "logo.png")

    if not os.path.exists(logo_path):
        st.error(f"❌ File not found: {logo_path}")
        return

    with open(logo_path, "rb") as f:
        logo_base64 = base64.b64encode(f.read()).decode()

    st.markdown(f"""
        <div style="display:flex; flex-direction:column; align-items:center; justify-content:center; margin-bottom:30px; margin-top:30px">
            <img src="data:image/png;base64,{logo_base64}"
                 style="height:100px; width:auto; border:none; outline:none; box-shadow:none; display:block;" />
            <div style="
                text-align:center;
                color:#E0E3FF;
                font-family:'Climate Crisis', sans-serif;
                font-size: 3.5rem;
                line-height: 1.1;
                margin-top: 10px;
            ">
                SNAP<br/>CLASS
            </div>
        </div>
    """, unsafe_allow_html=True)