import io

import streamlit as st


@st.dialog("Share Class Link")
def share_subject_dialog(subject_name, subject_code):
    app_domain = "snapclass-main-class.streamlit.app"
    join_url = f"{app_domain}/?join-code={subject_code}"

    st.header("Scan to join")

    col1, col2 = st.columns(2)

    with col1:
        st.markdown("### Copy Link")
        st.code(join_url, language="text")
        st.code(subject_code, language="text")
        st.info("Copy this link to share on WhatsApp or Email")

    with col2:
        st.markdown("### Scan to Join")

        try:
            import segno  # pip install segno

            qr = segno.make(join_url)
            out = io.BytesIO()
            qr.save(out, kind="png", scale=10, border=1)
            st.image(out.getvalue(), caption=f"QR code for joining {subject_name}")
        except ImportError:
            st.warning("QR needs the 'segno' package: pip install segno")