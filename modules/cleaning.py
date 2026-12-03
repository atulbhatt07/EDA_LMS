import streamlit as st
import pandas as pd
import numpy as np

def _log(message):
    st.session_state.cleaning_log.append(message)

def render_cleaning():
    if st.session_state.original_df is None:
        st.info("Upload a CSV dataset first."); return
    if not st.session_state.eda_completed:
        st.warning("Complete and mark the EDA review before cleaning. Open Exploratory Data Analysis first.")
        return
    if st.session_state.cleaned_df is None:
        st.session_state.cleaned_df = st.session_state.original_df.copy(deep=True)
    df = st.session_state.cleaned_df
    st.write("All actions below apply to a working copy. The original uploaded CSV remains unchanged.")
    st.caption(f"Working copy: {len(df):,} rows × {len(df.columns):,} columns")
    with st.expander("1 · Missing values", expanded=True):
        missing_cols = df.columns[df.isna().any()].tolist()
        if not missing_cols: st.success("No missing values found.")
        else:
            col = st.selectbox("Column", missing_cols, key="miss_col")
            method = st.selectbox("Action", ["Drop rows missing this column", "Fill with mean", "Fill with median", "Fill with mode", "Fill with custom value"], key="miss_method")
            custom = st.text_input("Custom fill value", key="custom_fill") if method == "Fill with custom value" else None
            if st.button("Apply missing-value action"):
                if method == "Drop rows missing this column":
                    before=len(df); st.session_state.cleaned_df = df.dropna(subset=[col]).copy(); _log(f"Dropped {before-len(st.session_state.cleaned_df)} rows missing {col}.")
                elif method == "Fill with mean":
                    if not pd.api.types.is_numeric_dtype(df[col]): st.error("Mean is only available for numerical columns.")
                    else: st.session_state.cleaned_df[col] = df[col].fillna(df[col].mean()); _log(f"Filled missing {col} values with mean.")
                elif method == "Fill with median":
                    if not pd.api.types.is_numeric_dtype(df[col]): st.error("Median is only available for numerical columns.")
                    else: st.session_state.cleaned_df[col] = df[col].fillna(df[col].median()); _log(f"Filled missing {col} values with median.")
                elif method == "Fill with mode":
                    mode=df[col].mode(dropna=True)
                    if mode.empty: st.error("No mode is available for this column.")
                    else: st.session_state.cleaned_df[col] = df[col].fillna(mode.iloc[0]); _log(f"Filled missing {col} values with mode.")
                else:
                    value = custom
                    if pd.api.types.is_numeric_dtype(df[col]):
                        try: value = float(custom)
                        except (TypeError, ValueError): st.error("Enter a valid numeric fill value."); value=None
                    if value is not None: st.session_state.cleaned_df[col] = df[col].fillna(value); _log(f"Filled missing {col} values with a custom value.")
                st.rerun()
    with st.expander("2 · Duplicate rows"):
        count=int(df.duplicated().sum()); st.write(f"Duplicate rows currently detected: **{count}**")
        if st.button("Remove duplicate rows"):
            st.session_state.cleaned_df = df.drop_duplicates().copy(); _log(f"Removed {count} duplicate rows."); st.rerun()
    with st.expander("3 · Outliers (IQR)"):
        nums=df.select_dtypes(include="number").columns.tolist()
        if not nums: st.info("No numerical columns.")
        else:
            col=st.selectbox("Numerical column", nums, key="out_col")
            q1,q3=df[col].quantile([.25,.75]); iqr=q3-q1; low=q1-1.5*iqr; high=q3+1.5*iqr
            mask=(df[col]<low)|(df[col]>high); count=int(mask.sum())
            st.write(f"Detected **{count}** IQR outliers. Bounds: {low:.4g} to {high:.4g}")
            action=st.radio("Treatment", ["Remove outlier rows", "Cap values to IQR bounds"], horizontal=True)
            if st.button("Apply outlier treatment"):
                if action=="Remove outlier rows": st.session_state.cleaned_df=df.loc[~mask].copy(); _log(f"Removed {count} rows with IQR outliers in {col}.")
                else: st.session_state.cleaned_df=df.copy(); st.session_state.cleaned_df[col]=df[col].clip(low,high); _log(f"Capped {count} IQR outliers in {col}.")
                st.rerun()
    with st.expander("4 · Data types"):
        col=st.selectbox("Column to convert", df.columns, key="dtype_col")
        dtype=st.selectbox("Target type", ["string", "integer", "float", "datetime", "category"], key="dtype_target")
        if st.button("Convert data type"):
            try:
                converted=df.copy()
                if dtype=="integer": converted[col]=pd.to_numeric(converted[col], errors="raise").astype("Int64")
                elif dtype=="float": converted[col]=pd.to_numeric(converted[col], errors="raise")
                elif dtype=="datetime": converted[col]=pd.to_datetime(converted[col], errors="raise")
                elif dtype=="category": converted[col]=converted[col].astype("category")
                else: converted[col]=converted[col].astype("string")
                st.session_state.cleaned_df=converted; _log(f"Converted {col} to {dtype}."); st.rerun()
            except Exception as exc: st.error(f"Conversion failed: {exc}")
    with st.expander("5 · Column management"):
        col=st.selectbox("Column", df.columns, key="manage_col")
        new_name=st.text_input("New column name", value=str(col), key="rename_value")
        c1,c2=st.columns(2)
        if c1.button("Rename column"):
            if not new_name.strip(): st.error("Column name cannot be empty.")
            elif new_name != col and new_name in df.columns: st.error("That column name already exists.")
            else: st.session_state.cleaned_df=df.rename(columns={col:new_name}); _log(f"Renamed column {col} to {new_name}."); st.rerun()
        if c2.button("Remove selected column"):
            st.session_state.cleaned_df=df.drop(columns=[col]); _log(f"Removed column {col}."); st.rerun()
        if st.button("Remove all-empty columns"):
            empty=[c for c in df.columns if df[c].isna().all()]
            st.session_state.cleaned_df=df.drop(columns=empty); _log(f"Removed all-empty columns: {empty or 'none'}."); st.rerun()
    with st.expander("6 · Text cleaning"):
        text_cols=df.select_dtypes(include=["object","string","category"]).columns.tolist()
        if not text_cols: st.info("No text columns detected.")
        else:
            col=st.selectbox("Text column", text_cols, key="text_col")
            action=st.selectbox("Standardization", ["Trim leading/trailing spaces", "Lowercase", "Uppercase", "Title Case"])
            if st.button("Apply text cleaning"):
                result=df.copy(); s=result[col].astype("string")
                if action=="Trim leading/trailing spaces": result[col]=s.str.strip()
                elif action=="Lowercase": result[col]=s.str.lower()
                elif action=="Uppercase": result[col]=s.str.upper()
                else: result[col]=s.str.title()
                st.session_state.cleaned_df=result; _log(f"Applied {action.lower()} to {col}."); st.rerun()
    st.divider()
    st.markdown("#### Current cleaned preview")
    st.dataframe(st.session_state.cleaned_df.head(20), use_container_width=True)
    # Final quality gate: do not mark the workflow complete while common
    # data-quality issues remain in the working copy.
    remaining_missing = int(st.session_state.cleaned_df.isna().sum().sum())
    remaining_duplicates = int(st.session_state.cleaned_df.duplicated().sum())

    st.markdown("#### Final data-quality check")
    q1, q2 = st.columns(2)
    q1.metric("Missing cells remaining", remaining_missing)
    q2.metric("Duplicate rows remaining", remaining_duplicates)

    if remaining_missing == 0 and remaining_duplicates == 0:
        if st.button("Mark cleaning reviewed", type="primary"):
            st.session_state.cleaning_reviewed = True
            st.success("Quality checks passed. Comparison and downloads are now available.")
    else:
        st.warning(
            "Cleaning is not complete yet. Resolve all remaining missing values "
            "and duplicate rows before marking the dataset as reviewed."
        )
        if remaining_duplicates > 0 and st.button("Remove all remaining duplicate rows"):
            before = len(st.session_state.cleaned_df)
            st.session_state.cleaned_df = st.session_state.cleaned_df.drop_duplicates().copy()
            removed = before - len(st.session_state.cleaned_df)
            _log(f"Removed {removed} remaining duplicate rows in final quality check.")
            st.rerun()
