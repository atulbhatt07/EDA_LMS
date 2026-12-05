import pandas as pd
import plotly.express as px
import streamlit as st

from modules.analysis_utils import (
    classify_columns,
    get_working_dataframe,
    numeric_values,
    plotly_dark,
)


def _working_dataset():
    return get_working_dataframe(
        st.session_state.original_df,
        st.session_state.cleaned_df,
    )


def render_eda_landing():
    st.markdown("""
    <div class="hero-card">
        <div class="hero-eyebrow">EDA OVERVIEW</div>
        <div class="hero-title">Exploratory Data Analysis</div>
        <div class="hero-description">
            Discover patterns, understand distributions, and uncover
            relationships hidden inside your dataset.
        </div>
    </div>
    """, unsafe_allow_html=True)

    if st.session_state.original_df is None:
        st.info("Upload a dataset to explore the Univariate and Multivariate workspaces.")
    else:
        df = _working_dataset()
        kinds = classify_columns(df)
        metrics = st.columns(4)
        metrics[0].metric("Rows", f"{len(df):,}")
        metrics[1].metric("Features", f"{len(df.columns):,}")
        metrics[2].metric("Numerical", f"{len(kinds['numerical']):,}")
        metrics[3].metric(
            "Categorical / date",
            f"{len(kinds['categorical']) + len(kinds['datetime']):,}",
        )

    st.markdown("### Choose an analysis")
    left, right = st.columns(2, gap="large")
    with left:
        st.markdown("""
        <div class="eda-feature-card">
            <div class="eda-card-kicker">01 · INDIVIDUAL FEATURES</div>
            <div class="eda-card-title">Univariate Analysis</div>
            <div class="eda-card-description">
                Analyze individual variables to understand their distributions,
                statistical properties, frequency patterns, and anomalies.
            </div>
            <ul>
                <li>Numerical and categorical feature analysis</li>
                <li>Distribution plots and frequency profiles</li>
                <li>Statistical summaries and outlier screening</li>
                <li>Rule-based interpretations with evidence</li>
            </ul>
        </div>
        """, unsafe_allow_html=True)
        if st.button("Open Univariate Analysis", type="primary", use_container_width=True):
            st.session_state.active_page = "Univariate Analysis"
            st.rerun()

    with right:
        st.markdown("""
        <div class="eda-feature-card">
            <div class="eda-card-kicker">02 · FEATURE RELATIONSHIPS</div>
            <div class="eda-card-title">Multivariate Analysis</div>
            <div class="eda-card-description">
                Explore relationships between multiple variables and identify
                patterns, correlations, and dependencies.
            </div>
            <ul>
                <li>Correlation analysis and pairwise relationships</li>
                <li>Scatter, grouped-comparison, and association plots</li>
                <li>Chi-square tests and effect-size summaries</li>
                <li>PCA, exploratory clustering, and feature networks</li>
            </ul>
        </div>
        """, unsafe_allow_html=True)
        if st.button("Open Multivariate Analysis", use_container_width=True):
            st.session_state.active_page = "Multivariate Analysis"
            st.rerun()

    if st.session_state.original_df is not None:
        if st.button("Mark EDA review complete", type="primary"):
            st.session_state.eda_completed = True
            st.session_state.visualization_reviewed = True
            st.success("EDA review recorded. Continue to outlier screening or data preparation.")


def render_statistical_summary():
    df = _working_dataset()
    if df is None:
        st.info("Upload a CSV or Excel dataset to view its statistical summary.")
        return

    st.markdown("### STATISTICAL SUMMARY")
    st.caption("Summary statistics use the working dataset; the original upload is not modified.")
    kinds = classify_columns(df)

    numeric_columns = kinds["numerical"]
    if numeric_columns:
        numeric = df[numeric_columns].apply(pd.to_numeric, errors="coerce")
        numeric = numeric.replace([float("inf"), float("-inf")], float("nan"))
        summary = numeric.describe().T
        summary["median"] = numeric.median()
        summary["variance"] = numeric.var()
        summary["skewness"] = numeric.skew()
        summary["kurtosis"] = numeric.kurtosis()
        st.markdown("#### Numerical features")
        st.dataframe(summary.round(4), use_container_width=True)
    else:
        st.info("No numerical features were detected.")

    categorical_columns = kinds["categorical"]
    if categorical_columns:
        st.markdown("#### Categorical features")
        rows = []
        for column in categorical_columns:
            values = df[column].dropna()
            mode = values.mode()
            rows.append({
                "Feature": column,
                "Unique categories": int(values.nunique()),
                "Mode": str(mode.iloc[0]) if not mode.empty else None,
                "Mode count": int((values == mode.iloc[0]).sum()) if not mode.empty else 0,
                "Missing values": int(df[column].isna().sum()),
            })
        st.dataframe(pd.DataFrame(rows), use_container_width=True)

    if kinds["datetime"]:
        st.markdown("#### Date/time features")
        rows = []
        for column in kinds["datetime"]:
            dates = pd.to_datetime(df[column], format="mixed", errors="coerce", utc=True).dropna()
            rows.append({
                "Feature": column,
                "Valid dates": len(dates),
                "Unique dates": dates.nunique(),
                "Earliest": dates.min() if len(dates) else None,
                "Latest": dates.max() if len(dates) else None,
                "Missing values": int(df[column].isna().sum()),
            })
        st.dataframe(pd.DataFrame(rows), use_container_width=True)

    missing = df.isna().sum().rename("Missing values").rename_axis("Feature").reset_index()
    if missing["Missing values"].sum():
        chart = px.bar(
            missing[missing["Missing values"] > 0],
            x="Feature",
            y="Missing values",
            title="Missing values by feature",
        )
        st.plotly_chart(plotly_dark(chart), use_container_width=True)


def render_outlier_analysis():
    df = _working_dataset()
    if df is None:
        st.info("Upload a CSV or Excel dataset to inspect outliers.")
        return

    st.markdown("### OUTLIER DETECTION")
    st.caption("The 1.5×IQR rule is a screening heuristic; flagged observations are not automatically errors.")
    numeric_columns = classify_columns(df)["numerical"]
    rows = []
    for column in numeric_columns:
        values = numeric_values(df[column])
        if values.empty:
            continue
        q1, q3 = values.quantile([.25, .75])
        iqr = q3 - q1
        lower, upper = q1 - 1.5 * iqr, q3 + 1.5 * iqr
        count = int(((values < lower) | (values > upper)).sum())
        rows.append({
            "Feature": column,
            "Q1": q1,
            "Q3": q3,
            "Lower fence": lower,
            "Upper fence": upper,
            "Outliers": count,
            "Outlier %": count / len(values) * 100,
        })

    if rows:
        summary = pd.DataFrame(rows)
        st.dataframe(summary.round(4), use_container_width=True)
        column = st.selectbox("Feature to inspect", [row["Feature"] for row in rows])
        values = numeric_values(df[column])
        if len(values):
            fig = px.box(
                pd.DataFrame({str(column): values}),
                y=str(column),
                points="outliers",
                title=f"IQR outlier view: {column}",
                color_discrete_sequence=["#638cff"],
            )
            st.plotly_chart(plotly_dark(fig), use_container_width=True)
    else:
        st.info("No numerical observations are available for IQR screening.")

    if st.button("Mark outlier review complete", type="primary"):
        st.session_state.outliers_reviewed = True
        st.success("Outlier review recorded.")


render_eda = render_statistical_summary
