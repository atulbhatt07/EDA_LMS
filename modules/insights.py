import numpy as np
import pandas as pd
import streamlit as st
from scipy import stats
from sklearn.cluster import KMeans
from sklearn.impute import SimpleImputer
from sklearn.metrics import silhouette_score
from sklearn.preprocessing import StandardScaler

from modules.analysis_utils import classify_columns, get_working_dataframe, numeric_values, sample_frame
from modules.multivariate import calculate_categorical_association

MAX_INSIGHT_ROWS = 50_000


def generate_rule_based_insights(df: pd.DataFrame) -> list[dict[str, str]]:
    insights: list[dict[str, str]] = []
    kinds = classify_columns(df)
    stats_df = sample_frame(df, MAX_INSIGHT_ROWS)

    for column in kinds["numerical"][:30]:
        values = numeric_values(stats_df[column])
        missing_pct = df[column].isna().mean() * 100 if len(df) else 0
        if missing_pct >= 20:
            insights.append({
                "title": f"Missingness in {column}",
                "explanation": "A substantial portion of this feature is missing.",
                "evidence": f"{missing_pct:.1f}% missing ({int(df[column].isna().sum()):,} rows)",
                "importance": "High" if missing_pct >= 50 else "Medium",
                "next_step": "Review missingness patterns and select an imputation strategy only if justified.",
            })
        if len(values) >= 3 and values.nunique() > 1:
            skew = float(values.skew())
            if abs(skew) >= 1:
                direction = "right" if skew > 0 else "left"
                insights.append({
                    "title": f"Skewed distribution: {column}",
                    "explanation": f"The distribution has a pronounced tail to the {direction}.",
                    "evidence": f"skewness = {skew:.3f}; sample valid n = {len(values):,}",
                    "importance": "Medium",
                    "next_step": "Inspect the distribution and consider robust summaries or a domain-appropriate transformation.",
                })
            q1, q3 = values.quantile([.25, .75])
            iqr = q3 - q1
            if iqr > 0:
                count = int(((values < q1 - 1.5 * iqr) | (values > q3 + 1.5 * iqr)).sum())
                outlier_pct = count / len(values) * 100
                if outlier_pct >= 2:
                    insights.append({
                        "title": f"IQR extremes: {column}",
                        "explanation": "Several observations are outside the 1.5×IQR screening fences; this is a flag, not proof of error.",
                        "evidence": f"{count:,} sampled values ({outlier_pct:.2f}%), fences [{q1 - 1.5 * iqr:.4g}, {q3 + 1.5 * iqr:.4g}]",
                        "importance": "Medium",
                        "next_step": "Inspect the flagged records before deciding whether to retain or transform them.",
                    })

    for column in kinds["categorical"][:30]:
        labels = df[column].astype("string").fillna("(Missing)")
        counts = labels.value_counts()
        if len(counts) > 1:
            share = float(counts.iloc[0] / max(len(labels), 1) * 100)
            if share >= 80:
                insights.append({
                    "title": f"Category imbalance: {column}",
                    "explanation": f"The most frequent category represents {share:.1f}% of records.",
                    "evidence": f"{counts.index[0]}: {int(counts.iloc[0]):,} of {len(labels):,} rows; {len(counts)} observed levels",
                    "importance": "Medium",
                    "next_step": "Check whether model evaluation or group comparisons need imbalance-aware methods.",
                })

    numeric_columns = [
        column for column in kinds["numerical"]
        if numeric_values(df[column]).nunique() > 1
    ][:20]
    if len(numeric_columns) >= 2:
        correlation_data = stats_df[numeric_columns].apply(pd.to_numeric, errors="coerce")
        correlation_data = correlation_data.replace([np.inf, -np.inf], np.nan)
        correlation = correlation_data.corr(method="spearman")
        for i, first in enumerate(numeric_columns):
            for second in numeric_columns[i + 1:]:
                value = correlation.loc[first, second]
                if pd.notna(value) and abs(value) >= .8:
                    direction = "positive" if value > 0 else "negative"
                    insights.append({
                        "title": f"Strong {direction} relationship",
                        "explanation": f"{first} and {second} move together monotonically in a {direction} direction.",
                        "evidence": f"Spearman ρ = {value:.3f}; paired sample rows = {int(correlation_data[[first, second]].dropna().shape[0]):,}",
                        "importance": "High",
                        "next_step": "Check for redundant features and confirm the relationship is not driven by confounding or shared units.",
                    })

    category_candidates = [
        column for column in kinds["categorical"]
        if 2 <= df[column].nunique(dropna=True) <= 20
    ][:6]
    association_data = stats_df[category_candidates]
    for index, first in enumerate(category_candidates):
        for second in category_candidates[index + 1:]:
            _, result = calculate_categorical_association(
                association_data[first],
                association_data[second],
            )
            if result["p_value"] is not None and result["p_value"] < .05 and result["cramers_v"] >= .2:
                insights.append({
                    "title": f"Category association: {first} and {second}",
                    "explanation": "The observed category proportions differ across these features; this is an association, not causation.",
                    "evidence": f"χ²({result['degrees_of_freedom']}) = {result['chi2']:.3f}, p = {result['p_value']:.4g}, Cramér’s V = {result['cramers_v']:.3f}",
                    "importance": "Medium",
                    "next_step": "Review the contingency table and expected cell counts before drawing conclusions.",
                })

    for numeric in kinds["numerical"][:5]:
        for category in category_candidates[:5]:
            labels = stats_df[category].astype("string").fillna("(Missing)")
            if labels.nunique() > 10:
                continue
            sample = pd.DataFrame({
                "value": numeric_values(stats_df[numeric]),
                "group": labels,
            }).dropna()
            groups = [
                rows["value"].to_numpy()
                for _, rows in sample.groupby("group", observed=True)
                if len(rows) >= 2
            ]
            combined_values = np.concatenate(groups) if groups else np.array([])
            if len(groups) >= 2 and combined_values.size and np.unique(combined_values).size > 1:
                test = stats.kruskal(*groups)
                if test.pvalue < .05:
                    insights.append({
                        "title": f"Group difference: {numeric} by {category}",
                        "explanation": "The distribution of this numeric feature differs across at least some category groups; the test does not identify which groups differ.",
                        "evidence": f"Kruskal–Wallis H = {test.statistic:.3f}, p = {test.pvalue:.4g}, n = {len(sample):,}",
                        "importance": "Medium",
                        "next_step": "Inspect group summaries and use a multiple-comparison procedure for follow-up tests.",
                    })

    if len(numeric_columns) >= 3 and len(df) >= 20:
        matrix = stats_df[numeric_columns].apply(pd.to_numeric, errors="coerce")
        matrix = matrix.replace([np.inf, -np.inf], np.nan)
        matrix = matrix.dropna(axis=1, how="all")
        matrix = sample_frame(matrix, 3_000)
        usable = [column for column in matrix if matrix[column].nunique(dropna=True) > 1]
        if len(usable) >= 3 and len(matrix) >= 20:
            scaled = StandardScaler().fit_transform(
                SimpleImputer(strategy="median").fit_transform(matrix[usable])
            )
            labels = KMeans(n_clusters=3, random_state=42, n_init=10).fit_predict(scaled)
            score = silhouette_score(scaled, labels) if len(np.unique(labels)) > 1 else -1
            if score >= .35:
                insights.append({
                    "title": "Potential multivariate clusters",
                    "explanation": "A simple three-cluster screening found groups with measurable separation in standardized numeric feature space.",
                    "evidence": f"Silhouette score = {score:.3f}; sample n = {len(matrix):,}",
                    "importance": "Medium",
                    "next_step": "Inspect the PCA and K-Means views under EDA; clusters are exploratory, not ground-truth classes.",
                })

    return insights


def render_ai_insights():
    df = get_working_dataframe(
        st.session_state.original_df,
        st.session_state.cleaned_df,
    )
    if df is None:
        st.info("Upload a CSV or Excel dataset to generate insights.")
        return

    st.markdown("### STATISTICAL INSIGHTS")
    st.caption(
        "Rule-based interpretations computed from this dataset; no AI model is configured. "
        "Use domain knowledge to validate each finding."
    )
    with st.spinner("Calculating statistical patterns…"):
        insights = generate_rule_based_insights(df)

    if not insights:
        st.success("No strong rule-based findings met the current screening thresholds.")
        return

    st.caption(f"{len(insights)} data-supported observations found.")
    for insight in insights:
        with st.container(border=True):
            heading, importance = st.columns([4, 1])
            heading.markdown(f"**{insight['title']}**")
            importance.caption(f"● {insight['importance']}")
            st.write(insight["explanation"])
            st.caption(f"Evidence: {insight['evidence']}")
            st.caption(f"Recommended next step: {insight['next_step']}")
