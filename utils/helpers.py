import streamlit as st

def apply_theme():
    st.markdown("""
    <style>
    .block-container {padding-top: 2rem; padding-bottom: 3rem; max-width: 1450px;}
    [data-testid="stMetric"] {background: rgba(128,128,128,.07); padding: 14px 16px; border-radius: 12px; border: 1px solid rgba(128,128,128,.16);}
    div[data-testid="stFileUploader"] {border-radius: 14px;}
    h1 {letter-spacing: -0.03em;}
    </style>
    """, unsafe_allow_html=True)
