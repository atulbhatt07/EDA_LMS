import io
import zipfile

import pandas as pd
import streamlit as st
from openpyxl.utils.exceptions import InvalidFileException
from xlrd.biffh import XLRDError

from utils.validation import validate_data_file


@st.cache_data(show_spinner=False, max_entries=1)
def _excel_sheets(raw: bytes) -> tuple[str, ...]:
    with pd.ExcelFile(io.BytesIO(raw)) as workbook:
        return tuple(workbook.sheet_names)


@st.cache_data(show_spinner=False, max_entries=1)
def _load_dataframe(raw: bytes, extension: str, sheet_name: str | None) -> pd.DataFrame:
    if extension == ".csv":
        for encoding in ("utf-8-sig", "utf-8", "cp1252", "latin-1"):
            try:
                return pd.read_csv(io.BytesIO(raw), encoding=encoding)
            except UnicodeDecodeError:
                continue
        raise ValueError("Could not decode this CSV. Save it as UTF-8 and upload again.")

    return pd.read_excel(io.BytesIO(raw), sheet_name=sheet_name)


def _valid_dataframe(df: pd.DataFrame) -> None:
    if df.empty:
        raise ValueError("The selected sheet contains no data rows.")
    if len(df.columns) == 0:
        raise ValueError("No columns were found in the selected file.")


def render_upload():
    uploaded = st.file_uploader(
        "Choose a data file",
        type=["csv", "xlsx", "xls"],
        help="Upload a .csv, .xlsx, or .xls file (maximum 100 MB).",
    )
    if uploaded is None:
        st.caption("Your original file is kept unchanged during this session.")
        return

    st.write(f"**File:** {uploaded.name}  ·  **Size:** {uploaded.size / (1024 * 1024):.2f} MB")
    try:
        validate_data_file(uploaded)
        raw = uploaded.getvalue()
        extension = uploaded.name.rsplit(".", 1)[-1].lower()
        sheet_name = None
        if extension in {"xlsx", "xls"}:
            sheets = _excel_sheets(raw)
            if not sheets:
                raise ValueError("No worksheets were found in this workbook.")
            sheet_name = st.selectbox(
                "Worksheet to analyze",
                sheets,
                key=f"upload_sheet_{uploaded.name}_{hash(raw)}",
            )
    except (
        InvalidFileException,
        OSError,
        ImportError,
        ValueError,
        UnicodeError,
        zipfile.BadZipFile,
        XLRDError,
    ) as exc:
        st.error(f"Could not inspect this file: {exc}")
        return

    if st.button("Analyze dataset", type="primary"):
        try:
            df = _load_dataframe(raw, f".{extension}", sheet_name)
            _valid_dataframe(df)
        except (
            InvalidFileException,
            OSError,
            ImportError,
            ValueError,
            UnicodeError,
            zipfile.BadZipFile,
            XLRDError,
        ) as exc:
            st.error(f"Upload failed: {exc}")
            return

        st.session_state.original_df = df.copy(deep=True)
        st.session_state.cleaned_df = df.copy(deep=True)
        st.session_state.filename = uploaded.name
        st.session_state.eda_completed = False
        st.session_state.visualization_reviewed = False
        st.session_state.outliers_reviewed = False
        st.session_state.cleaning_reviewed = False
        st.session_state.transformations_reviewed = False
        st.session_state.cleaning_log = []
        st.success("Dataset uploaded successfully. Your original data is preserved.")
        st.rerun()
