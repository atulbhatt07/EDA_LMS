import streamlit as st
import pandas as pd

from modules.analysis_utils import classify_columns, numeric_values

def _iqr_outlier_count(df):
    total = 0
    for col in classify_columns(df)["numerical"]:
        values = numeric_values(df[col])
        if values.empty:
            continue
        q1, q3 = values.quantile([.25, .75])
        iqr = q3 - q1
        if pd.notna(iqr):
            total += int(((values < q1 - 1.5 * iqr) | (values > q3 + 1.5 * iqr)).sum())
    return total

def render_comparison():
    original=st.session_state.original_df; cleaned=st.session_state.cleaned_df
    if original is None: st.info("Upload a CSV or Excel dataset first."); return
    if not st.session_state.transformations_reviewed:
        st.warning("Complete and review Data Transformation before comparing results.")
        return
    a,b=st.columns(2)
    with a:
        st.subheader("Original")
        st.metric("Rows", f"{len(original):,}")
        st.metric("Columns", f"{len(original.columns):,}")
        st.metric("Missing cells", f"{int(original.isna().sum().sum()):,}")
        st.metric("Duplicate rows", f"{int(original.duplicated().sum()):,}")
        st.metric("IQR outlier values", f"{_iqr_outlier_count(original):,}")
    with b:
        st.subheader("Cleaned")
        st.metric("Rows", f"{len(cleaned):,}", delta=len(cleaned)-len(original))
        st.metric("Columns", f"{len(cleaned.columns):,}", delta=len(cleaned.columns)-len(original.columns))
        st.metric("Missing cells", f"{int(cleaned.isna().sum().sum()):,}", delta=int(cleaned.isna().sum().sum()-original.isna().sum().sum()))
        st.metric("Duplicate rows", f"{int(cleaned.duplicated().sum()):,}", delta=int(cleaned.duplicated().sum()-original.duplicated().sum()))
        st.metric("IQR outlier values", f"{_iqr_outlier_count(cleaned):,}", delta=_iqr_outlier_count(cleaned)-_iqr_outlier_count(original))
    st.markdown("#### Data preparation activity log")
    if st.session_state.cleaning_log:
        for i,item in enumerate(st.session_state.cleaning_log,1): st.write(f"{i}. {item}")
    else: st.write("No cleaning operations were applied.")
    st.markdown("#### Cleaned data preview")
    st.dataframe(cleaned.head(20), use_container_width=True)
