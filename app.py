import streamlit as st
import pandas as pd
from modules.upload import render_upload
from modules.overview import render_overview
from modules.eda import render_eda
from modules.visualization import render_visualizations
from modules.cleaning import render_cleaning
from modules.comparison import render_comparison
from modules.report import render_downloads
from utils.helpers import apply_theme

st.set_page_config(page_title="SmartEDA", page_icon="📊", layout="wide")
apply_theme()

def init_state():
    defaults = {
        "original_df": None, "cleaned_df": None, "filename": None,
        "eda_completed": False, "cleaning_reviewed": False,
        "cleaning_log": [], "active_page": "Dashboard"
    }
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value

init_state()

with st.sidebar:
    st.title("📊 SmartEDA")
    st.caption("Explore. Understand. Clean.")
    pages = [
        "Dashboard", "Upload Dataset", "Dataset Overview",
        "Exploratory Data Analysis", "Data Visualization",
        "Data Cleaning", "Before & After Comparison", "Download Reports"
    ]
    page = st.radio("Workspace", pages, key="active_page")
    st.divider()
    if st.session_state.original_df is not None:
        st.success(f"Loaded: {st.session_state.filename}")
        st.caption(f"{len(st.session_state.original_df):,} rows · {len(st.session_state.original_df.columns):,} columns")
    if st.button("↻ Start a new analysis", use_container_width=True):
        for key in ["original_df", "cleaned_df", "filename", "eda_completed",
                    "cleaning_reviewed", "cleaning_log"]:
            st.session_state[key] = [] if key == "cleaning_log" else (False if key in ["eda_completed", "cleaning_reviewed"] else None)
        st.rerun()

if page == "Dashboard":
    st.title("SmartEDA")
    st.subheader("Automated Exploratory Data Analysis & CSV Cleaning")
    st.write("Upload a CSV dataset to profile its quality, explore patterns, apply transparent cleaning operations, and export the result.")
    if st.session_state.original_df is None:
        st.info("Get started by uploading a CSV dataset.")
        render_upload()
    else:
        df = st.session_state.original_df
        a,b,c,d = st.columns(4)
        a.metric("Rows", f"{len(df):,}")
        b.metric("Columns", f"{len(df.columns):,}")
        c.metric("Missing cells", f"{int(df.isna().sum().sum()):,}")
        d.metric("Duplicate rows", f"{int(df.duplicated().sum()):,}")
        st.dataframe(df.head(8), use_container_width=True)
        st.caption("Choose a section from the sidebar to continue.")
elif page == "Upload Dataset":
    st.title("Upload Dataset")
    render_upload()
elif page == "Dataset Overview":
    st.title("Dataset Overview")
    render_overview()
elif page == "Exploratory Data Analysis":
    st.title("Exploratory Data Analysis")
    render_eda()
elif page == "Data Visualization":
    st.title("Interactive Visualizations")
    render_visualizations()
elif page == "Data Cleaning":
    st.title("Data Cleaning")
    render_cleaning()
elif page == "Before & After Comparison":
    st.title("Before & After Comparison")
    render_comparison()
elif page == "Download Reports":
    st.title("Download Reports")
    render_downloads()
