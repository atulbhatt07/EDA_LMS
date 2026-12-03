# SmartEDA – Automated EDA & CSV Cleaning

A Streamlit application for CSV upload, dataset profiling, exploratory data analysis, interactive visualizations, guided cleaning, comparison, and downloads.

## Requirements
- Python 3.11 recommended
- pip
- macOS, Windows, or Linux

## Run on macOS

```bash
cd smart-eda
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
streamlit run app.py
```

Open the local URL printed by Streamlit (usually http://localhost:8501).

## Workflow
1. Upload a CSV from Dashboard or Upload Dataset.
2. Review Dataset Overview and Exploratory Data Analysis.
3. Click **Mark EDA as reviewed**.
4. Apply cleaning operations in Data Cleaning.
5. Click **Mark cleaning reviewed**.
6. Review Before & After Comparison.
7. Download the cleaned CSV, HTML report, and cleaning summary.

## Notes
- The original uploaded DataFrame is preserved separately from the working cleaned copy.
- Data is held in Streamlit session state for the current session.
- Upload size is limited to 100 MB by the application validator.
- CSV data is never executed as code.
- For public deployment, configure Streamlit server upload limits, authentication, and appropriate privacy controls.
