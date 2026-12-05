# SmartEDA – Exploratory Data Analysis Workspace

A Streamlit application for CSV and Excel data profiling, interactive exploratory analysis, data-quality review, guided cleaning, comparison, and downloadable reports.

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
1. **Data Collection:** upload CSV, XLSX, or XLS data. Excel workbooks can be analyzed one worksheet at a time.
2. **Data Cleaning:** review missing values and duplicate rows on a separate working copy.
3. **EDA:** use Univariate Analysis, Multivariate Analysis, Statistical Summary, Missing Values, and Data Quality workspaces.
4. **Rule-based Insights:** review evidence-backed statistical patterns and recommended follow-up.
5. **Identify Outliers:** screen numeric columns with the 1.5×IQR heuristic.
6. **Data Transformation:** optionally treat outliers, convert types, and standardize or manage columns.
7. **Communicate Results:** compare the original and working datasets, then export the cleaned CSV and reports.

The overview presents the guided process map and dashboard charts. EDA includes distribution and relationship plots, numerical and categorical summaries, association tests, and exploratory PCA/clustering. Rule-based findings are screening results, not causal conclusions or AI-generated recommendations. Review steps are accessible through the grouped navigation; mark the EDA, outlier, and transformation reviews complete to enable the dependent preparation and export actions. Remaining missing values or duplicates are reported but do not prevent export.

## Notes
- The original uploaded DataFrame is preserved separately from the working cleaned copy.
- Data is held in Streamlit session state for the current session.
- Upload size is limited to 100 MB by the application validator.
- CSV and Excel data are parsed as data and are never executed as code.
- XLSX support uses `openpyxl`; legacy XLS support uses `xlrd`.
- For public deployment, configure Streamlit server upload limits, authentication, and appropriate privacy controls.
