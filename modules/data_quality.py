import pandas as pd
import plotly.express as px
import streamlit as st

from modules.analysis_utils import classify_columns, get_working_dataframe, plotly_dark


def _working_dataset():
    return get_working_dataframe(
        st.session_state.original_df,
        st.session_state.cleaned_df,
    )


def render_missing_values_analysis():
    df = _working_dataset()
    if df is None:
        st.info("Upload a CSV or Excel dataset to inspect missing values.")
        return

    st.markdown("### MISSING VALUES ANALYSIS")
    missing_count = df.isna().sum()
    missing_pct = (missing_count / max(len(df), 1) * 100).round(2)
    profile = pd.DataFrame({
        "Missing values": missing_count,
        "Missing %": missing_pct,
        "Present values": len(df) - missing_count,
    }).sort_values("Missing values", ascending=False)

    metric_a, metric_b, metric_c = st.columns(3)
    metric_a.metric("Missing cells", f"{int(missing_count.sum()):,}")
    metric_b.metric("Columns with missing data", f"{int((missing_count > 0).sum()):,}")
    metric_c.metric(
        "Completeness",
        f"{100 * (1 - missing_count.sum() / max(df.size, 1)):.1f}%",
    )

    affected = profile[profile["Missing values"] > 0].reset_index(names="Column")
    if affected.empty:
        st.success("The working dataset contains no missing values.")
    else:
        fig = px.bar(
            affected.sort_values("Missing %"),
            x="Missing %",
            y="Column",
            orientation="h",
            color="Missing %",
            color_continuous_scale=["#39c6e8", "#a78bfa", "#ef6f83"],
            title="Missingness by column",
            hover_data=["Missing values", "Present values"],
        )
        fig.update_layout(coloraxis_showscale=False)
        st.plotly_chart(plotly_dark(fig), use_container_width=True)
        st.markdown("#### Missingness pattern (sample)")
        sample = df.iloc[:200, :40].isna().T
        pattern = px.imshow(
            sample,
            aspect="auto",
            color_continuous_scale=["#172338", "#ef6f83"],
            labels={"x": "Sample row", "y": "Column", "color": "Missing"},
            title="Pink cells indicate missing values",
        )
        st.plotly_chart(plotly_dark(pattern), use_container_width=True)
        st.markdown("#### Suggested review")
        for _, row in affected.head(10).iterrows():
            column = row["Column"]
            dtype = df[column].dtype
            recommendation = (
                "Consider median or domain-informed imputation; inspect skew and outliers first."
                if pd.api.types.is_numeric_dtype(dtype)
                else "Consider mode, an explicit 'Unknown' category, or leaving values missing."
            )
            st.markdown(
                f"- **{column}**: {int(row['Missing values']):,} missing "
                f"({row['Missing %']:.2f}%). {recommendation}"
            )

    st.markdown("#### Column-level profile")
    st.dataframe(profile, use_container_width=True)
    st.caption("This page is read-only. Apply changes in Data Cleaning; the original upload is preserved.")


def render_data_quality_report():
    df = _working_dataset()
    if df is None:
        st.info("Upload a CSV or Excel dataset to create a quality report.")
        return

    numeric = classify_columns(df)["numerical"]
    missing = int(df.isna().sum().sum())
    duplicates = int(df.duplicated().sum())
    constant = [column for column in df.columns if df[column].nunique(dropna=False) <= 1]
    high_cardinality = [
        column for column in df.columns
        if df[column].nunique(dropna=True) > min(100, max(int(len(df) * .5), 10))
    ]

    st.markdown("### DATA QUALITY REPORT")
    metrics = st.columns(4)
    metrics[0].metric("Rows", f"{len(df):,}")
    metrics[1].metric("Columns", f"{len(df.columns):,}")
    metrics[2].metric("Missing cells", f"{missing:,}")
    metrics[3].metric("Duplicate rows", f"{duplicates:,}")

    report = pd.DataFrame(index=df.columns)
    report["Data type"] = df.dtypes.astype(str)
    report["Non-missing"] = df.notna().sum()
    report["Missing values"] = df.isna().sum()
    report["Missing %"] = (df.isna().mean() * 100).round(2) if len(df) else 0.0
    report["Unique values"] = df.nunique(dropna=True)
    report["Unique %"] = (df.nunique(dropna=True) / max(len(df), 1) * 100).round(2)
    report["Constant"] = report.index.isin(constant)
    report["High cardinality"] = report.index.isin(high_cardinality)
    report["Numeric"] = report.index.isin(numeric)
    st.dataframe(report, use_container_width=True)

    issues = []
    if missing:
        issues.append(f"{missing:,} missing cells across {(df.isna().any()).sum():,} columns")
    if duplicates:
        issues.append(f"{duplicates:,} duplicate rows")
    if constant:
        issues.append(f"{len(constant)} constant columns")
    if high_cardinality:
        issues.append(f"{len(high_cardinality)} high-cardinality columns")
    if issues:
        st.warning("Review needed: " + "; ".join(issues) + ".")
    else:
        st.success("No missing, duplicate, constant, or high-cardinality issues were detected.")

    csv = report.to_csv(index=True).encode("utf-8-sig")
    st.download_button(
        "Download data quality report (CSV)",
        data=csv,
        file_name="smarteda_data_quality_report.csv",
        mime="text/csv",
    )
