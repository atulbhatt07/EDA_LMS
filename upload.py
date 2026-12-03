import streamlit as st
import pandas as pd
from utils.validation import validate_csv

def render_upload():
    uploaded = st.file_uploader("Choose a CSV file", type=["csv"], help="Upload a .csv file (maximum 100 MB).")
    if uploaded is None:
        st.caption("Your original file is kept unchanged during this session.")
        return
    st.write(f"**File:** {uploaded.name}  ·  **Size:** {uploaded.size / (1024*1024):.2f} MB")
    if st.button("Analyze dataset", type="primary"):
        try:
            validate_csv(uploaded)
            raw = uploaded.getvalue()
            df = None
            errors = []
            for encoding in ("utf-8-sig", "utf-8", "cp1252", "latin-1"):
                try:
                    import io
                    df = pd.read_csv(io.BytesIO(raw), encoding=encoding)
                    break
                except UnicodeDecodeError as exc:
                    errors.append(str(exc))
            if df is None:
                raise ValueError("Could not decode this CSV. Please save it as UTF-8 and upload again.")
            if df.empty:
                raise ValueError("The CSV contains no data rows.")
            if len(df.columns) == 0:
                raise ValueError("No columns were found in this CSV.")
            st.session_state.original_df = df.copy(deep=True)
            st.session_state.cleaned_df = df.copy(deep=True)
            st.session_state.filename = uploaded.name
            st.session_state.eda_completed = False
            st.session_state.cleaning_reviewed = False
            st.session_state.cleaning_log = []
            st.success("Dataset uploaded successfully. Your original data is preserved.")
            st.rerun()
        except Exception as exc:
            st.error(f"Upload failed: {exc}")
