MAX_FILE_SIZE = 100 * 1024 * 1024

def validate_csv(uploaded_file):
    if not uploaded_file.name.lower().endswith(".csv"):
        raise ValueError("Only CSV files are supported.")
    if uploaded_file.size == 0:
        raise ValueError("The uploaded file is empty.")
    if uploaded_file.size > MAX_FILE_SIZE:
        raise ValueError("File exceeds the 100 MB upload limit.")
    # Reject obvious non-text payloads; CSV remains parsed by pandas.
    sample = uploaded_file.getvalue()[:4096]
    if b"\x00" in sample:
        raise ValueError("This does not appear to be a valid text CSV file.")
