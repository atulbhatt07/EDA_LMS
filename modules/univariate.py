from __future__ import annotations

import re

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from scipy import stats

from modules.analysis_utils import (
    MAX_STAT_SAMPLE,
    category_labels,
    classify_columns,
    datetime_values,
    get_working_dataframe,
    numeric_values,
    plotly_dark,
    sample_frame,
)


def calculate_numeric_summary(series: pd.Series) -> dict[str, object]:
    values = numeric_values(series)
    mode_values = values.mode().head(3).tolist() if not values.empty else []
    summary: dict[str, object] = {
        "Count": int(len(values)),
        "Mean": values.mean() if len(values) else None,
        "Median": values.median() if len(values) else None,
        "Mode": ", ".join(map(str, mode_values)) if mode_values else None,
        "Standard deviation": values.std(ddof=1) if len(values) > 1 else None,
        "Variance": values.var(ddof=1) if len(values) > 1 else None,
        "Minimum": values.min() if len(values) else None,
        "Maximum": values.max() if len(values) else None,
        "Range": values.max() - values.min() if len(values) else None,
        "Q1": values.quantile(.25) if len(values) else None,
        "Q3": values.quantile(.75) if len(values) else None,
        "IQR": values.quantile(.75) - values.quantile(.25) if len(values) else None,
        "Skewness": values.skew() if len(values) >= 3 and values.nunique() > 1 else None,
        "Kurtosis": values.kurtosis() if len(values) >= 4 and values.nunique() > 1 else None,
        "Missing values": int(series.isna().sum()),
        "Unique values": int(series.nunique(dropna=True)),
        "Non-finite values": int(
            (pd.to_numeric(series, errors="coerce").notna().sum()) - len(values)
        ),
    }
    return summary


def calculate_categorical_summary(
    series: pd.Series,
) -> tuple[dict[str, object], pd.DataFrame]:
    labels = category_labels(series)
    frequencies = labels.value_counts(dropna=False).rename_axis("Category").rename("Count")
    table = frequencies.to_frame()
    table["Percentage"] = table["Count"] / max(len(series), 1) * 100

    non_missing = series.dropna()
    mode = non_missing.mode()
    stats_summary: dict[str, object] = {
        "Total records": int(len(series)),
        "Unique categories": int(series.nunique(dropna=True)),
        "Most frequent category": str(frequencies.index[0]) if len(frequencies) else None,
        "Least frequent category": str(frequencies.index[-1]) if len(frequencies) else None,
        "Mode": str(mode.iloc[0]) if not mode.empty else None,
        "Missing values": int(series.isna().sum()),
    }
    return stats_summary, table.reset_index()


def _format_value(value: object, precision: int = 4) -> str:
    if value is None or pd.isna(value):
        return "—"
    if isinstance(value, (int, np.integer)):
        return f"{value:,}"
    if isinstance(value, (float, np.floating)):
        return f"{value:,.{precision}g}"
    return str(value)


def _insight_card(title: str, explanation: str, evidence: str, importance: str, next_step: str):
    with st.container(border=True):
        top, badge = st.columns([4, 1])
        top.markdown(f"**{title}**")
        badge.caption(f"● {importance}")
        st.write(explanation)
        st.caption(f"Evidence: {evidence}")
        st.caption(f"Recommended next step: {next_step}")


def _numerical_insights(series: pd.Series, summary: dict[str, object]) -> list[tuple[str, str, str, str, str]]:
    values = numeric_values(series)
    insights: list[tuple[str, str, str, str, str]] = []
    skewness = summary["Skewness"]
    if skewness is not None and np.isfinite(skewness):
        if abs(skewness) <= .5:
            shape = "approximately symmetric"
        elif skewness > 0:
            shape = "positively skewed (a longer right tail)"
        else:
            shape = "negatively skewed (a longer left tail)"
        insights.append((
            "Distribution shape",
            f"The distribution is {shape}.",
            f"skewness = {skewness:.3f}",
            "Medium" if abs(skewness) > 1 else "Low",
            "Use the histogram and Q-Q plot to assess whether a transformation is useful."
        ))

    q1, q3 = summary["Q1"], summary["Q3"]
    if q1 is not None and q3 is not None and summary["IQR"] is not None:
        lower = q1 - 1.5 * summary["IQR"]
        upper = q3 + 1.5 * summary["IQR"]
        outlier_count = int(((values < lower) | (values > upper)).sum())
        outlier_pct = outlier_count / len(values) * 100 if len(values) else 0
        insights.append((
            "Extreme values",
            f"{outlier_count:,} observations fall outside the 1.5×IQR fences.",
            f"fences = [{lower:.4g}, {upper:.4g}], {outlier_pct:.2f}% of valid rows",
            "High" if outlier_pct >= 5 else "Medium" if outlier_count else "Low",
            "Inspect the flagged observations before deciding whether to cap or retain them."
        ))

    std, mean, value_range = (
        summary["Standard deviation"],
        summary["Mean"],
        summary["Range"],
    )
    if std is not None and np.isfinite(std):
        if mean is not None and abs(mean) > 1e-12:
            cv = abs(std / mean)
            label = "low" if cv < .1 else "high" if cv > 1 else "moderate"
            evidence = f"standard deviation = {std:.4g}, coefficient of variation = {cv:.3f}"
            insights.append((
                "Variability",
                f"Relative variability is {label} compared with the mean.",
                evidence,
                "Medium" if cv > 1 else "Low",
                "Review scale and units when comparing this spread with other variables."
            ))
        else:
            insights.append((
                "Variability",
                "Relative variability cannot be compared reliably because the mean is near zero.",
                f"standard deviation = {std:.4g}, range = {_format_value(value_range)}",
                "Low",
                "Compare the absolute spread with domain-specific tolerances."
            ))

    if len(values) >= 8 and values.nunique() > 1:
        test_values = values
        if len(test_values) > MAX_STAT_SAMPLE:
            test_values = test_values.sample(MAX_STAT_SAMPLE, random_state=42)
        normality = stats.normaltest(test_values.to_numpy())
        result = (
            "No strong evidence against a normal distribution was found"
            if normality.pvalue >= .05
            else "The normality test indicates a departure from a normal distribution"
        )
        insights.append((
            "Normality check",
            f"{result}; this test does not prove that the data are normal.",
            f"D’Agostino K² = {normality.statistic:.3f}, p = {normality.pvalue:.4g}, n = {len(test_values):,}",
            "Medium" if normality.pvalue < .05 else "Low",
            "Use the Q-Q plot and subject-matter context before selecting parametric methods."
        ))
    return insights


def _make_numeric_chart(
    series: pd.Series,
    column: object,
    chart_type: str,
    bins: int,
) -> tuple[go.Figure | None, str | None]:
    values = numeric_values(series)
    if values.empty:
        return None, "There are no finite numeric observations to plot."

    chart_df = sample_frame(values.to_frame(name="value"))
    chart_values = chart_df["value"]
    fig: go.Figure

    if chart_type in {"Histogram + KDE", "Density plot"}:
        fig = px.histogram(
            chart_df,
            x="value",
            nbins=bins,
            histnorm="probability density" if chart_type == "Density plot" else None,
            title=f"{chart_type}: {column}",
            color_discrete_sequence=["#638cff"],
        )
        if chart_type == "Histogram + KDE" and len(chart_values) > 1 and chart_values.nunique() > 1:
            grid = np.linspace(chart_values.min(), chart_values.max(), 250)
            if len(chart_values) <= MAX_STAT_SAMPLE:
                kde_values = chart_values
            else:
                kde_values = chart_values.sample(MAX_STAT_SAMPLE, random_state=42)
            try:
                density = stats.gaussian_kde(kde_values.to_numpy())(grid)
                fig.add_trace(go.Scatter(
                    x=grid,
                    y=density,
                    mode="lines",
                    name="KDE",
                    line={"color": "#39c6e8", "width": 3},
                ))
            except (ValueError, np.linalg.LinAlgError):
                fig.add_annotation(
                    text="KDE is unavailable for this sample.",
                    xref="paper",
                    yref="paper",
                    x=.5,
                    y=.95,
                    showarrow=False,
                    font={"color": "#f4b860"},
                )
    elif chart_type == "Box plot":
        fig = px.box(chart_df, y="value", points="outliers", title=f"Box plot: {column}")
    elif chart_type == "Violin plot":
        fig = px.violin(chart_df, y="value", box=True, points="outliers", title=f"Violin plot: {column}")
    elif chart_type == "ECDF":
        fig = px.ecdf(chart_df, x="value", title=f"Empirical CDF: {column}")
    elif chart_type == "Q-Q plot":
        if len(chart_values) < 3 or chart_values.nunique() < 2:
            return None, "A Q-Q plot needs at least three non-constant numeric observations."
        qq = stats.probplot(chart_values.to_numpy(), dist="norm")
        theoretical, ordered = qq[0]
        slope, intercept, _ = qq[1]
        fig = go.Figure()
        fig.add_trace(go.Scatter(
            x=theoretical, y=ordered, mode="markers", name="Observations",
            marker={"color": "#638cff", "size": 7},
        ))
        fig.add_trace(go.Scatter(
            x=theoretical,
            y=slope * theoretical + intercept,
            mode="lines",
            name="Normal reference",
            line={"color": "#39c6e8", "dash": "dash"},
        ))
        fig.update_layout(title=f"Normal Q-Q plot: {column}", xaxis_title="Theoretical quantiles", yaxis_title="Sample quantiles")
    elif chart_type == "Frequency distribution":
        fig = px.histogram(
            chart_df, x="value", nbins=bins, title=f"Frequency distribution: {column}",
            color_discrete_sequence=["#a78bfa"],
        )
    else:
        fig = px.box(chart_df, y="value", points="all", title=f"Outlier view: {column}")

    return plotly_dark(fig), None


def _make_categorical_chart(
    frequencies: pd.DataFrame,
    chart_type: str,
    top_n: int,
) -> go.Figure:
    chart_data = frequencies.sort_values("Count", ascending=False).copy()
    if len(chart_data) > top_n:
        other_count = int(chart_data.iloc[top_n:]["Count"].sum())
        chart_data = chart_data.iloc[:top_n].copy()
        chart_data.loc[len(chart_data)] = {
            "Category": "Other",
            "Count": other_count,
            "Percentage": other_count / max(int(frequencies["Count"].sum()), 1) * 100,
        }

    if chart_type == "Pie chart":
        fig = px.pie(chart_data, names="Category", values="Count", title="Category share")
    elif chart_type == "Donut chart":
        fig = px.pie(chart_data, names="Category", values="Count", hole=.62, title="Category share")
    elif chart_type == "Category percentage":
        fig = px.bar(chart_data, x="Category", y="Percentage", title="Category percentage")
    elif chart_type == "Pareto chart":
        chart_data["Cumulative %"] = chart_data["Percentage"].cumsum()
        fig = go.Figure()
        fig.add_bar(x=chart_data["Category"], y=chart_data["Count"], name="Count", marker_color="#638cff")
        fig.add_scatter(
            x=chart_data["Category"], y=chart_data["Cumulative %"],
            name="Cumulative %", yaxis="y2", mode="lines+markers",
            line={"color": "#39c6e8", "width": 3},
        )
        fig.update_layout(
            title="Pareto analysis",
            yaxis_title="Count",
            yaxis2={"title": "Cumulative %", "overlaying": "y", "side": "right", "range": [0, 100]},
        )
    elif chart_type == "Horizontal bar chart":
        fig = px.bar(
            chart_data.sort_values("Count"),
            x="Count",
            y="Category",
            orientation="h",
            title="Category frequency",
        )
    else:
        fig = px.bar(chart_data, x="Category", y="Count", title="Category frequency")
    return plotly_dark(fig)


def _reset_univariate():
    for key in list(st.session_state):
        if key.startswith(("uni_", "univariate_")):
            del st.session_state[key]
    st.rerun()


def render_univariate_analysis():
    original = st.session_state.original_df
    df = get_working_dataframe(original, st.session_state.cleaned_df)
    if df is None:
        st.info("Upload a CSV or Excel dataset to begin Univariate Analysis.")
        return

    st.markdown("### UNIVARIATE ANALYSIS")
    st.write("Examine one variable at a time. Statistics use available observations; missing values remain visible in the summary.")
    if st.button("Reset analysis", key="reset_univariate"):
        _reset_univariate()

    kinds = classify_columns(df)
    selectable = kinds["numerical"] + kinds["categorical"] + kinds["datetime"] + kinds["other"]
    if not selectable:
        st.warning("The dataset has no columns to analyze.")
        return

    column = st.selectbox("Feature", selectable, key="uni_column")
    if column in kinds["numerical"]:
        variable_type = "Numerical"
        chart_types = [
            "Histogram + KDE", "Box plot", "Violin plot", "Density plot",
            "ECDF", "Q-Q plot", "Frequency distribution", "Outlier view",
        ]
    elif column in kinds["datetime"]:
        variable_type = "Date/time"
        chart_types = ["Timeline", "Monthly frequency", "Value frequency"]
    else:
        variable_type = "Categorical" if column in kinds["categorical"] else "Other"
        chart_types = [
            "Bar chart", "Horizontal bar chart", "Count plot", "Pie chart",
            "Donut chart", "Category percentage", "Pareto chart",
        ]

    st.markdown(
        f'<div class="analysis-type-pill"><span>FEATURE TYPE</span><strong>{variable_type}</strong></div>',
        unsafe_allow_html=True,
    )

    selected_series = df[column]
    filtered_df = df
    with st.expander("Optional filters", expanded=False):
        if variable_type == "Numerical":
            values = numeric_values(selected_series)
            if len(values) and values.min() < values.max():
                low, high = float(values.min()), float(values.max())
                selected_range = st.slider(
                    "Value range",
                    min_value=low,
                    max_value=high,
                    value=(low, high),
                    key=f"uni_numeric_filter_{column}",
                )
                numeric_filter = pd.to_numeric(selected_series, errors="coerce")
                filtered_df = df.loc[
                    numeric_filter.between(
                        selected_range[0],
                        selected_range[1],
                        inclusive="both",
                    )
                ]
        elif variable_type == "Date/time":
            dates = datetime_values(selected_series).dropna()
            if len(dates):
                date_range = st.date_input(
                    "Date range",
                    value=(dates.min().date(), dates.max().date()),
                    key=f"uni_date_filter_{column}",
                )
                if isinstance(date_range, tuple) and len(date_range) == 2:
                    date_values = datetime_values(selected_series)
                    start, end = pd.Timestamp(date_range[0], tz="UTC"), pd.Timestamp(date_range[1], tz="UTC")
                    filtered_df = df.loc[date_values.between(start, end, inclusive="both")]
        else:
            labels = category_labels(selected_series)
            options = labels.value_counts().head(1_000).index.tolist()
            chosen = st.multiselect(
                "Category values (leave empty to include all)",
                options,
                key=f"uni_category_filter_{column}",
            )
            if chosen:
                filtered_df = df.loc[labels.isin(chosen)]

    series = filtered_df[column]
    st.markdown("#### Statistical profile")

    if variable_type == "Numerical":
        summary = calculate_numeric_summary(series)
        kpi_cols = st.columns(4)
        for container, (label, key) in zip(
            kpi_cols,
            [("Valid count", "Count"), ("Mean", "Mean"), ("Median", "Median"), ("Std. deviation", "Standard deviation")],
        ):
            container.metric(label, _format_value(summary[key]))

        stats_table = pd.DataFrame(
            {"Value": [_format_value(value) for value in summary.values()]},
            index=summary.keys(),
        )
        st.dataframe(stats_table, use_container_width=True)
        insights = _numerical_insights(series, summary)
        st.markdown("#### Statistical insights")
        if insights:
            for insight in insights:
                _insight_card(*insight)
        else:
            st.info("More valid, non-constant observations are needed for distribution interpretations.")

        chart_type = st.selectbox("Chart type", chart_types, key="uni_chart_type")
        bins = st.slider("Histogram bins", 5, 100, 30, key="uni_bins")
        fig, message = _make_numeric_chart(series, column, chart_type, bins)
    elif variable_type == "Date/time":
        dates = datetime_values(series).dropna()
        summary = {
            "Total records": int(len(series)),
            "Valid dates": int(len(dates)),
            "Missing values": int(series.isna().sum()),
            "Unique dates": int(dates.nunique()),
            "Earliest": dates.min() if len(dates) else None,
            "Latest": dates.max() if len(dates) else None,
        }
        st.dataframe(pd.DataFrame({"Value": summary}), use_container_width=True)
        chart_type = st.selectbox("Chart type", chart_types, key="uni_chart_type")
        if dates.empty:
            fig, message = None, "No valid date values are available."
        else:
            date_frame = pd.DataFrame({"Date": dates})
            if chart_type == "Timeline":
                by_date = date_frame.groupby("Date", as_index=False).size().rename(columns={"size": "Count"})
                fig = px.line(by_date, x="Date", y="Count", title=f"Timeline: {column}")
            elif chart_type == "Monthly frequency":
                by_month = date_frame.assign(Month=date_frame["Date"].dt.to_period("M").astype(str))
                by_month = by_month.groupby("Month", as_index=False).size().rename(columns={"size": "Count"})
                fig = px.bar(by_month, x="Month", y="Count", title=f"Monthly frequency: {column}")
            else:
                by_value = date_frame.groupby("Date", as_index=False).size().rename(columns={"size": "Count"})
                fig = px.bar(by_value.head(100), x="Date", y="Count", title=f"Date frequency: {column}")
            fig, message = plotly_dark(fig), None
    else:
        summary, frequencies = calculate_categorical_summary(series)
        kpi_cols = st.columns(4)
        for container, (label, key) in zip(
            kpi_cols,
            [
                ("Records", "Total records"),
                ("Unique categories", "Unique categories"),
                ("Most frequent", "Most frequent category"),
                ("Missing values", "Missing values"),
            ],
        ):
            container.metric(label, _format_value(summary[key]))
        st.dataframe(
            pd.DataFrame({"Value": list(summary.values())}, index=summary.keys()),
            use_container_width=True,
        )
        top_n = st.slider(
            "Top categories to display",
            min_value=5,
            max_value=50,
            value=15,
            key="uni_top_n",
        )
        chart_type = st.selectbox("Chart type", chart_types, key="uni_chart_type")
        fig = _make_categorical_chart(frequencies, chart_type, top_n)
        st.markdown("#### Category frequencies")
        st.dataframe(frequencies.head(top_n).round({"Percentage": 2}), use_container_width=True)

    st.markdown("#### Visualization")
    if message:
        st.info(message)
    elif fig is not None:
        st.plotly_chart(fig, use_container_width=True)
        safe_column = re.sub(r"[^A-Za-z0-9_-]+", "_", str(column)).strip("_") or "feature"
        st.download_button(
            "Download interactive chart (HTML)",
            data=fig.to_html(full_html=True, include_plotlyjs="cdn").encode("utf-8"),
            file_name=f"smarteda_{safe_column}_{chart_type.lower().replace(' ', '_')}.html",
            mime="text/html",
            key=f"download_uni_chart_{safe_column}",
        )
