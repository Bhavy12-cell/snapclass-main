import streamlit as st


def style_base_layout():
    st.markdown("""
    <style>
        @import url('https://fonts.googleapis.com/css2?family=Climate+Crisis&family=Outfit:wght@100..900&display=swap');

        .stApp {
            background: #5865F2 !important;
        }

        /* Card container */
.stApp div[data-testid="stColumn"]:has(button) {
    background-color: #E0E3FF !important;
    padding: 1rem 1.5rem 1.2rem 1.5rem !important;
    border-radius: 3rem !important;
    height: auto !important;
    text-align: left !important;
}

/* Gap between header, image, button */
.stApp div[data-testid="stColumn"]:has(button) [data-testid="stVerticalBlock"] {
    gap: 0.6rem !important;
}

/* Card images */
.stApp div[data-testid="stColumn"]:has(button) img {
    display: block !important;
    margin: 0 !important;
}

.stApp div[data-testid="stColumn"]:has(button) [data-testid="stImage"] {
    margin: 0 !important;
}

/* Card buttons */
.stApp div[data-testid="stColumn"]:has(button) button {
    display: inline-block !important;
    margin: 0 !important;
}

        .block-container {
            max-width: 100% !important;
            padding-top: 2rem !important;
        }
    </style>
    """, unsafe_allow_html=True)


def style_background_dashboard():
    st.markdown("""
    <style>
        .stApp {
            background: #E0E3FF !important;
            min-height: 100vh !important;
        }
    </style>
    """, unsafe_allow_html=True)


def hide_streamlit_elements():
    st.markdown("""
    <style>
        #MainMenu,
        footer,
        header {
            visibility: hidden;
        }

        .block-container {
            max-width: 100% !important;
            padding-top: 2rem !important;
            padding-left: 3rem !important;
            padding-right: 3rem !important;
        }

        .stApp h1,
        [data-testid="stMarkdownContainer"] h1,
        h1 {
            font-family: 'Climate Crisis', sans-serif !important;
            font-size: 3.5rem !important;
            line-height: 1.1 !important;
            margin-bottom: 0rem !important;
        }

        .stApp h2,
        [data-testid="stMarkdownContainer"] h2,
        h2 {
            font-family: 'Climate Crisis', sans-serif !important;
            font-size: 2rem !important;
            line-height: 0.9 !important;
            margin-bottom: 0rem !important;
        }

        h3,
        h4,
        p {
            font-family: 'Outfit', sans-serif !important;
        }

        button[kind="primary"],
        button[kind="secondary"] {
            border-radius: 1.5rem !important;
            background: #8B5CF6 !important;
            color: white !important;
            padding: 9px 9px !important;
            border: none !important;
            transition: transform 0.25s ease-in-out !important;
        }

        button[kind="tertiary"] {
            border-radius: 1.5rem !important;
            background: black !important;
            color: white !important;
            padding: 10px 20px !important;
            border: none !important;
            transition: transform 0.25s ease-in-out !important;
        }

        button:hover {
            transform: scale(1.05) !important;
        }
    </style>
    """, unsafe_allow_html=True)