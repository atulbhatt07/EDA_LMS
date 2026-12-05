from pathlib import PurePath

MAX_FILE_SIZE = 100 * 1024 * 1024
SUPPORTED_EXTENSIONS = {".csv", ".xlsx", ".xls"}


def validate_data_file(uploaded_file):
    extension = PurePath(uploaded_file.name).suffix.lower()
    if extension not in SUPPORTED_EXTENSIONS:
        raise ValueError("Upload a CSV, XLSX, or XLS file.")
    if uploaded_file.size == 0:
        raise ValueError("The uploaded file is empty.")
    if uploaded_file.size > MAX_FILE_SIZE:
        raise ValueError("File exceeds the 100 MB upload limit.")

    sample = uploaded_file.getvalue()[:4096]
    if extension == ".csv" and b"\x00" in sample:
        raise ValueError("This does not appear to be a valid text CSV file.")


def validate_csv(uploaded_file):
    validate_data_file(uploaded_file)
    if PurePath(uploaded_file.name).suffix.lower() != ".csv":
        raise ValueError("Only CSV files are supported.")
