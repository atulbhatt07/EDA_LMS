import pandas as pd
import streamlit as st

from modules.analysis_utils import classify_columns, numeric_values


def _working_copy():
    if st.session_state.original_df is None:
        return None
    if st.session_state.cleaned_df is None:
        st.session_state.cleaned_df = st.session_state.original_df.copy(deep=True)
    return st.session_state.cleaned_df


def _log(message):
    st.session_state.cleaning_log.append(message)


def _save_cleaning_update(df, message):
    st.session_state.cleaned_df = df
    _log(message)
    for key in [
        "cleaning_reviewed",
        "eda_completed",
        "visualization_reviewed",
        "outliers_reviewed",
        "transformations_reviewed"
    ]:
        st.session_state[key] = False


def _save_transformation(df, message):
    st.session_state.cleaned_df = df
    st.session_state.transformations_reviewed = False
    _log(message)


def render_cleaning():
    if st.session_state.original_df is None:
        st.info("Upload a CSV or Excel dataset first.")
        return

    df = _working_copy()
    st.write(
        "Review missing values and duplicate rows before analysis. "
        "All changes apply to a working copy; the uploaded file stays unchanged."
    )
    st.caption(f"Working copy: {len(df):,} rows × {len(df.columns):,} columns")

    with st.expander("Missing values", expanded=True):
        missing_cols = df.columns[df.isna().any()].tolist()
        if not missing_cols:
            st.success("No missing values found.")
        else:
            col = st.selectbox("Column", missing_cols, key="miss_col")
            methods = ["Drop rows missing this column"]
            if pd.api.types.is_numeric_dtype(df[col]):
                methods.extend(["Fill with mean", "Fill with median"])
            methods.extend(["Fill with mode", "Fill with custom value"])
            method = st.selectbox("Action", methods, key="miss_method")
            custom = (
                st.text_input("Custom fill value", key="custom_fill")
                if method == "Fill with custom value" else None
            )

            if st.button("Apply missing-value action"):
                updated = df.copy(deep=True)
                try:
                    if method == "Drop rows missing this column":
                        before = len(updated)
                        updated = updated.dropna(subset=[col])
                        message = f"Dropped {before - len(updated)} rows missing {col}."
                    elif method == "Fill with mean":
                        value = updated[col].mean()
                        if pd.isna(value):
                            raise ValueError(f"No mean is available for {col}.")
                        updated[col] = updated[col].fillna(value)
                        message = f"Filled missing {col} values with mean."
                    elif method == "Fill with median":
                        value = updated[col].median()
                        if pd.isna(value):
                            raise ValueError(f"No median is available for {col}.")
                        updated[col] = updated[col].fillna(value)
                        message = f"Filled missing {col} values with median."
                    elif method == "Fill with mode":
                        modes = updated[col].mode(dropna=True)
                        if modes.empty:
                            raise ValueError(f"No mode is available for {col}.")
                        updated[col] = updated[col].fillna(modes.iloc[0])
                        message = f"Filled missing {col} values with mode."
                    else:
                        value = custom
                        if pd.api.types.is_numeric_dtype(updated[col]):
                            value = float(custom)
                        updated[col] = updated[col].fillna(value)
                        message = f"Filled missing {col} values with a custom value."
                except (TypeError, ValueError) as exc:
                    st.error(f"Could not apply this action: {exc}")
                else:
                    _save_cleaning_update(updated, message)
                    st.rerun()

    with st.expander("Duplicate rows"):
        duplicate_count = int(df.duplicated().sum())
        st.write(f"Duplicate rows currently detected: **{duplicate_count}**")
        if st.button("Remove duplicate rows"):
            updated = df.drop_duplicates().copy()
            _save_cleaning_update(
                updated, f"Removed {duplicate_count} duplicate rows."
            )
            st.rerun()

    st.markdown("### Cleaning review")
    metric_a, metric_b = st.columns(2)
    metric_a.metric("Missing cells remaining", f"{int(df.isna().sum().sum()):,}")
    metric_b.metric("Duplicate rows remaining", f"{int(df.duplicated().sum()):,}")
    st.caption(
        "You can continue with known data-quality issues; review them here and "
        "decide whether they need treatment for your analysis."
    )
    if st.button("Mark data cleaning reviewed", type="primary"):
        st.session_state.cleaning_reviewed = True
        st.success("Cleaning review complete. Continue to EDA.")

    st.markdown("### Working data preview")
    st.dataframe(df.head(20), use_container_width=True)


def render_transformations():
    if st.session_state.original_df is None:
        st.info("Upload a CSV or Excel dataset first.")
        return
    if not st.session_state.eda_completed or not st.session_state.outliers_reviewed:
        st.warning(
            "Mark the EDA review complete and review outliers before transforming "
            "the dataset."
        )
        return

    df = _working_copy()
    if len(df.columns) == 0:
        st.error("No columns remain to transform.")
        return

    st.write(
        "Apply outlier treatments and structural changes after reviewing the "
        "dataset. Every successful operation is added to the activity log."
    )
    st.caption(f"Working copy: {len(df):,} rows × {len(df.columns):,} columns")

    with st.expander("Outlier treatment (IQR)", expanded=True):
        numeric_cols = classify_columns(df)["numerical"]
        if not numeric_cols:
            st.info("No numerical columns are available.")
        else:
            col = st.selectbox("Numerical column", numeric_cols, key="transform_outlier_col")
            values = numeric_values(df[col])
            if values.empty:
                st.info("This column contains no numeric values to screen.")
            else:
                q1, q3 = values.quantile([.25, .75])
                iqr = q3 - q1
                lower, upper = q1 - 1.5 * iqr, q3 + 1.5 * iqr
                numeric_series = pd.to_numeric(df[col], errors="coerce").replace(
                    [float("inf"), float("-inf")],
                    float("nan"),
                )
                mask = (numeric_series < lower) | (numeric_series > upper)
                count = int(mask.sum())
                st.write(
                    f"Detected **{count}** IQR outliers. Bounds: "
                    f"{lower:.4g} to {upper:.4g}"
                )
                action = st.radio(
                    "Treatment",
                    ["Remove outlier rows", "Cap values to IQR bounds"],
                    horizontal=True,
                    key="transform_outlier_action"
                )
                if st.button("Apply outlier treatment"):
                    updated = df.copy(deep=True)
                    if action == "Remove outlier rows":
                        updated = updated.loc[~mask].copy()
                        message = f"Removed {count} rows with IQR outliers in {col}."
                    else:
                        clipped = numeric_series.clip(lower, upper)
                        updated[col] = updated[col].where(numeric_series.isna(), clipped)
                        message = f"Capped {count} IQR outliers in {col}."
                    _save_transformation(updated, message)
                    st.rerun()

    with st.expander("Convert data types"):
        col = st.selectbox("Column to convert", df.columns, key="dtype_col")
        dtype = st.selectbox(
            "Target type",
            ["string", "integer", "float", "datetime", "category"],
            key="dtype_target"
        )
        if st.button("Convert data type"):
            try:
                updated = df.copy(deep=True)
                if dtype == "integer":
                    updated[col] = pd.to_numeric(updated[col], errors="raise").astype("Int64")
                elif dtype == "float":
                    updated[col] = pd.to_numeric(updated[col], errors="raise")
                elif dtype == "datetime":
                    updated[col] = pd.to_datetime(updated[col], errors="raise")
                elif dtype == "category":
                    updated[col] = updated[col].astype("category")
                else:
                    updated[col] = updated[col].astype("string")
            except (TypeError, ValueError) as exc:
                st.error(f"Conversion failed: {exc}")
            else:
                _save_transformation(updated, f"Converted {col} to {dtype}.")
                st.rerun()

    with st.expander("Manage columns"):
        col = st.selectbox("Column", df.columns, key="manage_col")
        new_name = st.text_input("New column name", value=str(col), key="rename_value")
        action_a, action_b = st.columns(2)
        if action_a.button("Rename column"):
            if not new_name.strip():
                st.error("Column name cannot be empty.")
            elif new_name != col and new_name in df.columns:
                st.error("That column name already exists.")
            else:
                updated = df.rename(columns={col: new_name})
                _save_transformation(updated, f"Renamed column {col} to {new_name}.")
                st.rerun()
        if action_b.button("Remove selected column"):
            updated = df.drop(columns=[col])
            _save_transformation(updated, f"Removed column {col}.")
            st.rerun()
        if st.button("Remove all-empty columns"):
            empty_cols = [column for column in df.columns if df[column].isna().all()]
            updated = df.drop(columns=empty_cols)
            _save_transformation(updated, f"Removed all-empty columns: {empty_cols or 'none'}.")
            st.rerun()

    with st.expander("Standardize text"):
        text_cols = df.select_dtypes(include=["object", "string", "category"]).columns.tolist()
        if not text_cols:
            st.info("No text columns detected.")
        else:
            col = st.selectbox("Text column", text_cols, key="text_col")
            action = st.selectbox(
                "Standardization",
                ["Trim leading/trailing spaces", "Lowercase", "Uppercase", "Title Case"],
                key="text_action"
            )
            if st.button("Apply text transformation"):
                updated = df.copy(deep=True)
                text = updated[col].astype("string")
                if action == "Trim leading/trailing spaces":
                    updated[col] = text.str.strip()
                elif action == "Lowercase":
                    updated[col] = text.str.lower()
                elif action == "Uppercase":
                    updated[col] = text.str.upper()
                else:
                    updated[col] = text.str.title()
                _save_transformation(updated, f"Applied {action.lower()} to {col}.")
                st.rerun()

    st.markdown("### Transformation review")
    remaining_missing = int(df.isna().sum().sum())
    remaining_duplicates = int(df.duplicated().sum())
    metric_a, metric_b = st.columns(2)
    metric_a.metric("Missing cells", f"{remaining_missing:,}")
    metric_b.metric("Duplicate rows", f"{remaining_duplicates:,}")
    if remaining_missing or remaining_duplicates:
        st.info(
            "These remaining quality issues will be reported. You can proceed "
            "if they are intentional or acceptable for your analysis."
        )
    if st.button("Mark transformations reviewed", type="primary"):
        st.session_state.transformations_reviewed = True
        st.success("Transformation review complete. Your results are ready to communicate.")

    st.markdown("### Transformed data preview")
    st.dataframe(df.head(20), use_container_width=True)
