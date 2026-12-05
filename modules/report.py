import streamlit as st
from datetime import datetime

def render_downloads():
    original=st.session_state.original_df
    cleaned=st.session_state.cleaned_df
    if original is None: st.info("Upload a CSV or Excel dataset first."); return
    if not st.session_state.eda_completed:
        st.warning("Mark the EDA review complete before downloading.")
        return
    if not st.session_state.outliers_reviewed:
        st.warning("Review Outlier Detection before downloading.")
        return
    if not st.session_state.transformations_reviewed:
        st.warning("Complete Data Transformation before downloading.")
        return

    remaining_missing = int(cleaned.isna().sum().sum())
    remaining_duplicates = int(cleaned.duplicated().sum())
    if remaining_missing > 0 or remaining_duplicates > 0:
        st.info(
            f"The report will note {remaining_missing:,} remaining missing cells and "
            f"{remaining_duplicates:,} duplicate rows. You may still export the data."
        )
    csv=cleaned.to_csv(index=False).encode("utf-8-sig")
    st.download_button("⬇ Download cleaned CSV", data=csv,
        file_name=f"{st.session_state.filename.rsplit('.',1)[0]}_cleaned.csv",
        mime="text/csv", type="primary", use_container_width=True)
    summary = [
        "SmartEDA Data Preparation Summary",
        f"Generated: {datetime.now().isoformat(timespec='seconds')}",
        f"Original file: {st.session_state.filename}",
        f"Original shape: {original.shape}",
        f"Cleaned shape: {cleaned.shape}",
        f"Original missing cells: {int(original.isna().sum().sum())}",
        f"Cleaned missing cells: {int(cleaned.isna().sum().sum())}",
        f"Original duplicate rows: {int(original.duplicated().sum())}",
        f"Cleaned duplicate rows: {int(cleaned.duplicated().sum())}",
        "", "Operations:"
    ] + [f"- {x}" for x in st.session_state.cleaning_log]
    st.download_button("⬇ Download cleaning summary (.txt)", data="\n".join(summary),
        file_name="smarteda_cleaning_summary.txt", mime="text/plain")
    report = f"""<!doctype html><html><head><meta charset="utf-8"><title>SmartEDA Report</title>
<style>body{{font-family:Arial,sans-serif;max-width:900px;margin:40px auto;color:#222}}table{{border-collapse:collapse;width:100%}}td,th{{border:1px solid #ddd;padding:8px;text-align:left}}th{{background:#f3f5f8}}</style></head><body>
<h1>SmartEDA EDA & Cleaning Report</h1><p>File: {st.session_state.filename}</p>
<h2>Dataset comparison</h2><table><tr><th>Metric</th><th>Original</th><th>Cleaned</th></tr>
<tr><td>Rows</td><td>{len(original)}</td><td>{len(cleaned)}</td></tr>
<tr><td>Columns</td><td>{len(original.columns)}</td><td>{len(cleaned.columns)}</td></tr>
<tr><td>Missing cells</td><td>{int(original.isna().sum().sum())}</td><td>{int(cleaned.isna().sum().sum())}</td></tr>
<tr><td>Duplicate rows</td><td>{int(original.duplicated().sum())}</td><td>{int(cleaned.duplicated().sum())}</td></tr></table>
<h2>Original descriptive statistics</h2>{original.describe(include="all").to_html()}
<h2>Data preparation activity</h2><ul>{''.join('<li>'+x.replace('&','&amp;').replace('<','&lt;').replace('>','&gt;')+'</li>' for x in st.session_state.cleaning_log) or '<li>No operations applied</li>'}</ul>
</body></html>"""
    st.download_button("⬇ Download EDA report (.html)", data=report.encode("utf-8"),
        file_name="smarteda_eda_report.html", mime="text/html")
