from html import escape

import streamlit as st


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