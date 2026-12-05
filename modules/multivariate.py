from __future__ import annotations

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from scipy import stats
from scipy.cluster.hierarchy import leaves_list, linkage
from scipy.spatial.distance import squareform
from sklearn.cluster import KMeans
from sklearn.decomposition import PCA
from sklearn.impute import SimpleImputer
from sklearn.metrics import silhouette_score
from sklearn.preprocessing import StandardScaler

from modules.analysis_utils import (
    MAX_CHART_ROWS,
    category_labels,
    classify_columns,
    get_working_dataframe,
    numeric_values,
    plotly_dark,
    sample_frame,
)

MAX_RELATIONSHIP_ROWS = 50_000


def calculate_numeric_relationship(
    df: pd.DataFrame,
    x_column: object,
    y_column: object,
) -> dict[str, object]:
    pairs = pd.DataFrame({
        "x": numeric_values(df[x_column]),
        "y": numeric_values(df[y_column]),
    }).dropna()
    pairs = sample_frame(pairs, MAX_RELATIONSHIP_ROWS)
    result: dict[str, object] = {
        "n": int(len(pairs)),
        "pearson": None,
        "spearman": None,
        "kendall": None,
        "covariance": None,
        "slope": None,
        "intercept": None,
        "regression_r2": None,
        "regression_p": None,
    }
    if len(pairs) < 2:
        return result

    x, y = pairs["x"], pairs["y"]
    result["covariance"] = x.cov(y)
    if x.nunique() > 1 and y.nunique() > 1:
        result["pearson"] = x.corr(y, method="pearson")
        result["spearman"] = x.corr(y, method="spearman")
        result["kendall"] = x.corr(y, method="kendall")
        regression = stats.linregress(x.to_numpy(), y.to_numpy())
        result["slope"] = regression.slope
        result["intercept"] = regression.intercept
        result["regression_r2"] = regression.rvalue ** 2
        result["regression_p"] = regression.pvalue
    return result


def calculate_categorical_association(
    first: pd.Series,
    second: pd.Series,
) -> tuple[pd.DataFrame, dict[str, object]]:
    table = pd.crosstab(category_labels(first), category_labels(second))
    result: dict[str, object] = {
        "chi2": None,
        "p_value": None,
        "degrees_of_freedom": None,
        "cramers_v": None,
        "sample_size": int(table.to_numpy().sum()),
        "minimum_expected_count": None,
    }
    if table.shape[0] < 2 or table.shape[1] < 2 or result["sample_size"] == 0:
        return table, result

    chi2, p_value, degrees, expected = stats.chi2_contingency(table.to_numpy(), correction=False)
    denominator = result["sample_size"] * min(table.shape[0] - 1, table.shape[1] - 1)
    result.update({
        "chi2": float(chi2),
        "p_value": float(p_value),
        "degrees_of_freedom": int(degrees),
        "cramers_v": float(np.sqrt(chi2 / denominator)) if denominator > 0 else None,
        "minimum_expected_count": float(expected.min()),
    })
    return table, result


def _format_number(value: object, digits: int = 4) -> str:
    if value is None or pd.isna(value):
        return "—"
    if isinstance(value, (int, np.integer)):
        return f"{value:,}"
    if isinstance(value, (float, np.floating)):
        return f"{value:,.{digits}g}"
    return str(value)


def _cap_categories(series: pd.Series, top_n: int) -> pd.Series:
    labels = category_labels(series)
    top = labels.value_counts().head(top_n).index
    return labels.where(labels.isin(top), "Other")


def _prepare_matrix(df: pd.DataFrame, columns: list[object]) -> tuple[pd.DataFrame, np.ndarray]:
    numeric = df[columns].apply(pd.to_numeric, errors="coerce")
    numeric = numeric.replace([np.inf, -np.inf], np.nan)
    usable = [
        column for column in numeric.columns
        if numeric[column].notna().any() and numeric[column].nunique(dropna=True) > 1
    ]
    numeric = numeric[usable]
    if numeric.empty:
        return numeric, np.empty((len(df), 0))
    numeric = sample_frame(numeric, MAX_CHART_ROWS)
    imputed = SimpleImputer(strategy="median").fit_transform(numeric)
    scaled = StandardScaler().fit_transform(imputed)
    return numeric, scaled


def _reset_multivariate():
    for key in list(st.session_state):
        if key.startswith("multi_"):
            del st.session_state[key]
    st.rerun()


def _mosaic_figure(table: pd.DataFrame, first_name: str, second_name: str) -> go.Figure:
    colors = px.colors.qualitative.Safe
    total = max(int(table.to_numpy().sum()), 1)
    x_cursor = 0.0
    fig = go.Figure()
    for row_name, row in table.iterrows():
        row_total = int(row.sum())
        if row_total == 0:
            continue
        width = row_total / total
        y_cursor = 0.0
        for column_index, (column_name, count) in enumerate(row.items()):
            height = int(count) / row_total
            if count:
                fig.add_shape(
                    type="rect",
                    x0=x_cursor,
                    x1=x_cursor + width,
                    y0=y_cursor,
                    y1=y_cursor + height,
                    fillcolor=colors[column_index % len(colors)],
                    line={"color": "#0b1020", "width": 1},
                )
                if width * height >= .025:
                    fig.add_annotation(
                        x=x_cursor + width / 2,
                        y=y_cursor + height / 2,
                        text=f"{column_name}<br>{int(count)}",
                        showarrow=False,
                        font={"size": 10, "color": "#fff"},
                    )
            y_cursor += height
        fig.add_annotation(
            x=x_cursor + width / 2,
            y=-.06,
            text=str(row_name),
            showarrow=False,
            font={"size": 10},
        )
        x_cursor += width

    fig.update_xaxes(range=[0, 1], showticklabels=False, title=first_name)
    fig.update_yaxes(range=[0, 1], showticklabels=False, title=second_name)
    return plotly_dark(fig, f"Mosaic plot: {first_name} × {second_name}")


def _numeric_relationships(df: pd.DataFrame, features: list[object], target: object, method: str):
    st.markdown("#### Numeric × numeric")
    if len(features) < 2:
        st.info("Select at least two numerical features in Analysis controls.")
        return

    options = [
        "Scatter plot",
        "Regression scatter",
        "Joint plot",
        "Hexbin plot",
        "Bubble chart",
        "3D scatter plot",
        "Pair plot",
        "Correlation heatmap",
    ]
    chart_type = st.selectbox("Relationship chart", options, key="multi_numeric_chart")
    sample_columns = features + ([target] if target is not None and target not in features else [])
    sample = sample_frame(df[sample_columns].copy())
    sample[features] = sample[features].apply(pd.to_numeric, errors="coerce")
    sample[features] = sample[features].replace([np.inf, -np.inf], np.nan)

    if chart_type in {"Scatter plot", "Regression scatter", "Joint plot", "Hexbin plot", "Bubble chart", "3D scatter plot"}:
        x_column, y_column = st.columns(2)
        x = x_column.selectbox("X feature", features, key="multi_x")
        y = y_column.selectbox("Y feature", [column for column in features if column != x], key="multi_y")
        relationship = calculate_numeric_relationship(df, x, y)

        if chart_type == "Scatter plot":
            fig = px.scatter(sample, x=x, y=y, color=target if target in sample.columns else None)
        elif chart_type == "Regression scatter":
            fig = px.scatter(sample, x=x, y=y, color=target if target in sample.columns else None)
            if relationship["slope"] is not None:
                line_x = np.linspace(sample[x].min(), sample[x].max(), 100)
                fig.add_trace(go.Scatter(
                    x=line_x,
                    y=relationship["intercept"] + relationship["slope"] * line_x,
                    mode="lines",
                    name="Linear fit",
                    line={"color": "#39c6e8", "width": 3},
                ))
        elif chart_type == "Joint plot":
            fig = px.scatter(sample, x=x, y=y, marginal_x="histogram", marginal_y="histogram")
        elif chart_type == "Hexbin plot":
            fig = px.density_heatmap(sample, x=x, y=y, nbinsx=35, nbinsy=35, color_continuous_scale="Viridis")
        elif chart_type == "Bubble chart":
            size_options = [column for column in features if column not in {x, y}]
            if not size_options:
                st.info("Select a third numerical feature in Analysis controls to size bubbles.")
                return
            size_column = st.selectbox("Bubble size", size_options, key="multi_bubble_size")
            fig = px.scatter(
                sample,
                x=x,
                y=y,
                size=size_column,
                color=target if target in sample.columns else None,
                size_max=35,
            )
        else:
            z_options = [column for column in features if column not in {x, y}]
            if not z_options:
                st.info("Select a third numerical feature to create a 3D scatter plot.")
                return
            z = st.selectbox("Z feature", z_options, key="multi_z")
            fig = px.scatter_3d(
                sample,
                x=x,
                y=y,
                z=z,
                color=target if target in sample.columns else None,
            )

        st.plotly_chart(plotly_dark(fig), use_container_width=True)
        st.caption(f"Chart uses {len(sample):,} of {len(df):,} rows when sampling is needed.")
        metrics = st.columns(4)
        for container, (label, key) in zip(
            metrics,
            [
                ("Pearson r", "pearson"),
                ("Spearman ρ", "spearman"),
                ("Kendall τ", "kendall"),
                ("Covariance", "covariance"),
            ],
        ):
            container.metric(label, _format_number(relationship[key]))
        st.caption(
            f"Paired sample observations: {relationship['n']:,}. "
            f"Linear fit R²: {_format_number(relationship['regression_r2'])}; "
            f"p = {_format_number(relationship['regression_p'])}. "
            "Associations do not establish causation."
        )
    elif chart_type == "Pair plot":
        chosen = st.multiselect(
            "Features for pair plot (up to 6)",
            features,
            default=features[:min(5, len(features))],
            key="multi_pair_features",
        )
        if len(chosen) > 6:
            st.warning("Choose six or fewer features so the pair plot remains readable.")
            return
        if len(chosen) < 2:
            st.info("Select at least two features.")
            return
        pair_columns = chosen + ([target] if target is not None and target not in chosen else [])
        pair_sample = sample_frame(df[pair_columns].copy(), 2_500)
        pair_sample[chosen] = pair_sample[chosen].apply(pd.to_numeric, errors="coerce")
        pair_sample[chosen] = pair_sample[chosen].replace([np.inf, -np.inf], np.nan)
        fig = px.scatter_matrix(pair_sample, dimensions=chosen, color=target if target in pair_sample.columns else None)
        fig.update_traces(diagonal_visible=False, showupperhalf=False)
        st.plotly_chart(plotly_dark(fig, "Pairwise relationships"), use_container_width=True)
    else:
        usable = [column for column in features if df[column].nunique(dropna=True) > 1]
        if len(usable) < 2:
            st.info("At least two non-constant numeric features are needed for correlations.")
            return
        correlation_data = sample_frame(df[usable], MAX_RELATIONSHIP_ROWS)
        correlation_data = correlation_data.apply(pd.to_numeric, errors="coerce")
        correlation_data = correlation_data.replace([np.inf, -np.inf], np.nan)
        correlations = correlation_data.corr(method=method)
        fig = px.imshow(
            correlations,
            text_auto=".2f",
            aspect="auto",
            zmin=-1,
            zmax=1,
            color_continuous_scale="RdBu_r",
            title=f"{method.title()} correlation matrix",
        )
        st.plotly_chart(plotly_dark(fig), use_container_width=True)
        st.caption(
            f"Correlation matrix uses {len(correlation_data):,} of {len(df):,} rows when sampling is needed."
        )
        pairs = correlations.where(np.triu(np.ones(correlations.shape), k=1).astype(bool)).stack()
        strong = [
            {"Feature 1": pair[0], "Feature 2": pair[1], "Correlation": value}
            for pair, value in pairs.items()
            if abs(value) >= .7
        ]
        if strong:
            st.markdown("**Strong relationships (|r| ≥ 0.70)**")
            st.dataframe(pd.DataFrame(strong).sort_values("Correlation", key=abs, ascending=False), use_container_width=True)
        else:
            st.info("No selected feature pair reached the |correlation| ≥ 0.70 screening threshold.")


def _numeric_by_category(df: pd.DataFrame, numeric_features: list[object], categorical_features: list[object]):
    st.markdown("#### Numeric × categorical")
    if not numeric_features or not categorical_features:
        st.info("Select at least one numerical and one categorical feature in Analysis controls.")
        return

    numeric = st.selectbox("Measure", numeric_features, key="multi_group_numeric")
    group = st.selectbox("Grouping feature", categorical_features, key="multi_group_category")
    chart_type = st.selectbox(
        "Comparison chart",
        [
            "Box plot",
            "Violin plot",
            "Strip plot",
            "Swarm-like strip (sampled)",
            "Mean comparison",
            "Distribution comparison",
        ],
        key="multi_group_chart",
    )
    group_data = df[[numeric, group]].copy()
    group_data[numeric] = pd.to_numeric(group_data[numeric], errors="coerce")
    group_data = group_data.replace([np.inf, -np.inf], np.nan).dropna(subset=[numeric])
    group_data[group] = _cap_categories(group_data[group], 20)
    chart_data = sample_frame(group_data, 20_000)

    if group_data.empty:
        st.info("No paired numeric and category observations are available.")
        return
    if chart_type == "Box plot":
        fig = px.box(chart_data, x=group, y=numeric, color=group, points="outliers")
    elif chart_type == "Violin plot":
        fig = px.violin(chart_data, x=group, y=numeric, color=group, box=True, points="outliers")
    elif chart_type in {"Strip plot", "Swarm-like strip (sampled)"}:
        fig = px.strip(chart_data, x=group, y=numeric, color=group)
    elif chart_type == "Mean comparison":
        means = chart_data.groupby(group, observed=True)[numeric].mean().reset_index()
        fig = px.bar(means, x=group, y=numeric, color=group, title=f"Mean {numeric} by {group}")
    else:
        fig = px.histogram(
            chart_data,
            x=numeric,
            color=group,
            histnorm="probability density",
            barmode="overlay",
            opacity=.65,
        )
    st.plotly_chart(plotly_dark(fig), use_container_width=True)
    if chart_type == "Swarm-like strip (sampled)":
        st.caption("This is a sampled strip plot; exact swarm placement is not implied.")

    grouped = group_data.groupby(group, observed=True)[numeric].agg(
        Mean="mean", Median="median", Standard_deviation="std", Count="count"
    ).reset_index()
    st.markdown("**Group summary**")
    st.dataframe(grouped.round(4), use_container_width=True)
    test_data = sample_frame(group_data, 20_000)
    groups = [
        values[numeric].dropna().to_numpy()
        for _, values in test_data.groupby(group, observed=True)
        if len(values[numeric].dropna()) >= 2
    ]
    combined_values = np.concatenate(groups) if groups else np.array([])
    if len(groups) >= 2 and combined_values.size and np.unique(combined_values).size > 1:
        test = stats.kruskal(*groups)
        st.caption(
            f"Kruskal–Wallis test on {len(test_data):,} sampled rows: "
            f"H = {test.statistic:.3f}, p = {test.pvalue:.4g}. "
            "This is an exploratory group comparison, not evidence of causation."
        )


def _categorical_relationships(df: pd.DataFrame, categorical_features: list[object]):
    st.markdown("#### Categorical × categorical")
    if len(categorical_features) < 2:
        st.info("Select at least two categorical features in Analysis controls.")
        return

    col_a, col_b = st.columns(2)
    first = col_a.selectbox("First category", categorical_features, key="multi_category_a")
    second = col_b.selectbox(
        "Second category",
        [column for column in categorical_features if column != first],
        key="multi_category_b",
    )
    chart_type = st.selectbox(
        "Association chart",
        ["Stacked bar", "Grouped bar", "Normalized stacked bar", "Contingency heatmap", "Mosaic plot"],
        key="multi_category_chart",
    )
    top_n = st.slider("Maximum categories per feature", 3, 30, 12, key="multi_category_top_n")
    first_values = _cap_categories(df[first], top_n)
    second_values = _cap_categories(df[second], top_n)
    table = pd.crosstab(first_values, second_values)
    if table.empty:
        st.info("No category observations are available.")
        return

    if chart_type == "Mosaic plot":
        fig = _mosaic_figure(table, str(first), str(second))
    elif chart_type == "Contingency heatmap":
        fig = px.imshow(
            table,
            text_auto=True,
            aspect="auto",
            color_continuous_scale="Viridis",
            title=f"Contingency counts: {first} × {second}",
        )
        fig = plotly_dark(fig)
    else:
        plotted = table.div(table.sum(axis=1), axis=0) * 100 if chart_type == "Normalized stacked bar" else table
        long = plotted.rename_axis(str(first)).reset_index().melt(
            id_vars=str(first), var_name=str(second), value_name="Percentage" if chart_type == "Normalized stacked bar" else "Count"
        )
        y_value = "Percentage" if chart_type == "Normalized stacked bar" else "Count"
        fig = px.bar(
            long,
            x=str(first),
            y=y_value,
            color=str(second),
            barmode="group" if chart_type == "Grouped bar" else "stack",
            title=f"{chart_type}: {first} × {second}",
        )
        fig = plotly_dark(fig)

    st.plotly_chart(fig, use_container_width=True)
    st.markdown("**Contingency table**")
    st.dataframe(table, use_container_width=True)

    association_data = sample_frame(
        pd.DataFrame({first: first_values, second: second_values}),
        MAX_RELATIONSHIP_ROWS,
    )
    _, association = calculate_categorical_association(
        association_data[first],
        association_data[second],
    )
    if association["p_value"] is None:
        st.info("A chi-square test requires at least two observed categories in each variable.")
        return

    cramers_v = association["cramers_v"]
    strength = (
        "negligible" if cramers_v < .1 else
        "small" if cramers_v < .3 else
        "moderate" if cramers_v < .5 else
        "large"
    )
    significance = "statistically significant" if association["p_value"] < .05 else "not statistically significant at α = 0.05"
    st.markdown(
        f"**Chi-square association:** {significance}; "
        f"χ²({association['degrees_of_freedom']}) = {association['chi2']:.3f}, "
        f"p = {association['p_value']:.4g}, Cramér’s V = {cramers_v:.3f} ({strength})."
    )
    st.caption(
        f"Association test uses {len(association_data):,} of {len(df):,} rows when sampling is needed."
    )
    if association["minimum_expected_count"] < 5:
        st.warning(
            "Some expected cell counts are below 5; interpret the asymptotic chi-square p-value cautiously."
        )
    st.caption("Association strength does not indicate causation.")


def _advanced_analysis(df: pd.DataFrame, features: list[object], target: object, method: str):
    st.markdown("#### Advanced multivariate analysis")
    analysis = st.selectbox(
        "Method",
        ["Principal Component Analysis (PCA)", "K-Means clustering", "Feature relationship network", "Correlation clustering"],
        key="multi_advanced_method",
    )
    if len(features) < 2:
        st.info("Select at least two numerical features in Analysis controls.")
        return

    numeric, scaled = _prepare_matrix(df, features)
    usable_features = numeric.columns.tolist()
    if len(usable_features) < 2 or scaled.shape[0] < 3:
        st.info("At least three rows and two non-constant, usable numeric features are required.")
        return
    analysis_df = numeric
    st.caption(
        f"Advanced calculations use {len(numeric):,} of {len(df):,} rows when sampling is needed."
    )

    if analysis == "Principal Component Analysis (PCA)":
        component_count = min(2, scaled.shape[0], scaled.shape[1])
        pca = PCA(n_components=component_count, random_state=42)
        transformed = pca.fit_transform(scaled)
        projection = pd.DataFrame(transformed, columns=[f"PC{i + 1}" for i in range(component_count)])
        if target is not None and target in df.columns:
            target_values = df.loc[analysis_df.index, target]
            projection["Target"] = category_labels(target_values).to_numpy()
        fig = px.scatter(
            projection,
            x="PC1",
            y="PC2",
            color="Target" if "Target" in projection.columns else None,
            title="PCA projection (standardized features)",
        )
        st.plotly_chart(plotly_dark(fig), use_container_width=True)
        variance = pd.DataFrame({
            "Component": [f"PC{i + 1}" for i in range(component_count)],
            "Explained variance ratio": pca.explained_variance_ratio_,
        })
        metrics = st.columns(component_count)
        for container, row in zip(metrics, variance.to_dict("records")):
            container.metric(row["Component"], f"{row['Explained variance ratio']:.1%} variance")
        loadings = pd.DataFrame(
            pca.components_.T,
            index=usable_features,
            columns=variance["Component"],
        )
        st.markdown("**Component loadings**")
        st.dataframe(loadings.round(3), use_container_width=True)
        st.caption("PCA axes are combinations of standardized input features.")

    elif analysis == "K-Means clustering":
        n_clusters = st.slider(
            "Number of clusters",
            min_value=2,
            max_value=min(8, scaled.shape[0] - 1),
            value=min(3, scaled.shape[0] - 1),
            key="multi_cluster_count",
        )
        model = KMeans(n_clusters=n_clusters, random_state=42, n_init=10)
        labels = model.fit_predict(scaled)
        projection = PCA(n_components=2, random_state=42).fit_transform(scaled)
        cluster_data = pd.DataFrame({"PC1": projection[:, 0], "PC2": projection[:, 1], "Cluster": labels.astype(str)})
        fig = px.scatter(cluster_data, x="PC1", y="PC2", color="Cluster", title="K-Means groups shown in PCA space")
        st.plotly_chart(plotly_dark(fig), use_container_width=True)
        distribution = pd.Series(labels).value_counts().sort_index().rename_axis("Cluster").rename("Rows").reset_index()
        st.dataframe(distribution, use_container_width=True)
        st.caption("Clusters are exploratory groupings, not ground-truth classes.")
        if 2 <= n_clusters < len(scaled) and len(np.unique(labels)) > 1 and len(scaled) <= 5_000:
            score = silhouette_score(scaled, labels)
            st.metric("Silhouette score", f"{score:.3f}")

    elif analysis == "Feature relationship network":
        threshold = st.slider("Minimum absolute correlation", .3, .95, .7, .05, key="multi_network_threshold")
        correlation = analysis_df.corr(method=method)
        edges = [
            (first, second, float(correlation.loc[first, second]))
            for index, first in enumerate(usable_features)
            for second in usable_features[index + 1:]
            if pd.notna(correlation.loc[first, second])
            and abs(correlation.loc[first, second]) >= threshold
        ]
        edges = sorted(edges, key=lambda edge: abs(edge[2]), reverse=True)[:60]
        if not edges:
            st.info("No feature pairs meet the selected relationship threshold.")
            return
        angles = np.linspace(0, 2 * np.pi, len(usable_features), endpoint=False)
        positions = {
            column: (np.cos(angle), np.sin(angle))
            for column, angle in zip(usable_features, angles)
        }
        fig = go.Figure()
        for first, second, value in edges:
            x1, y1 = positions[first]
            x2, y2 = positions[second]
            fig.add_trace(go.Scatter(
                x=[x1, x2], y=[y1, y2], mode="lines",
                line={"color": "#39c6e8" if value >= 0 else "#ef6f83", "width": 1 + 4 * abs(value)},
                opacity=.65, hovertemplate=f"{first} × {second}<br>correlation={value:.3f}<extra></extra>",
                showlegend=False,
            ))
        fig.add_trace(go.Scatter(
            x=[positions[column][0] for column in usable_features],
            y=[positions[column][1] for column in usable_features],
            mode="markers+text",
            text=[str(column) for column in usable_features],
            textposition="top center",
            marker={"size": 18, "color": "#8f72ff", "line": {"color": "#d9d4ff", "width": 1}},
            showlegend=False,
        ))
        fig.update_xaxes(visible=False)
        fig.update_yaxes(visible=False, scaleanchor="x", scaleratio=1)
        st.plotly_chart(plotly_dark(fig, "Feature relationship network"), use_container_width=True)
        st.caption("Cyan edges indicate positive correlation; coral edges indicate negative correlation.")

    else:
        correlation = analysis_df.corr(method=method).fillna(0)
        distance = 1 - correlation.abs()
        np.fill_diagonal(distance.values, 0)
        if len(usable_features) < 3:
            st.info("Correlation clustering needs at least three usable features.")
            return
        order = leaves_list(linkage(squareform(distance.to_numpy(), checks=False), method="average"))
        ordered = correlation.iloc[order, order]
        fig = px.imshow(
            ordered,
            text_auto=".2f",
            aspect="auto",
            zmin=-1,
            zmax=1,
            color_continuous_scale="RdBu_r",
            title="Features ordered by hierarchical correlation clustering",
        )
        st.plotly_chart(plotly_dark(fig), use_container_width=True)
        st.caption("Clustering uses distance = 1 − |correlation|; signed correlations remain visible.")


def render_multivariate_analysis():
    df = get_working_dataframe(
        st.session_state.original_df,
        st.session_state.cleaned_df,
    )
    if df is None:
        st.info("Upload a CSV or Excel dataset to begin Multivariate Analysis.")
        return

    st.markdown("### MULTIVARIATE ANALYSIS")
    st.write("Explore relationships between two or more variables. Associations and clusters are exploratory, not causal or ground-truth findings.")
    if st.button("Reset analysis", key="reset_multivariate"):
        _reset_multivariate()

    kinds = classify_columns(df)
    numeric_options = kinds["numerical"]
    category_options = kinds["categorical"] + kinds["other"]

    with st.expander("Analysis controls", expanded=True):
        control_a, control_b = st.columns(2)
        numeric_features = control_a.multiselect(
            "Numerical features",
            numeric_options,
            default=numeric_options[:min(5, len(numeric_options))],
            key="multi_numeric_features",
        )
        categorical_features = control_b.multiselect(
            "Categorical features",
            category_options,
            default=category_options[:min(3, len(category_options))],
            key="multi_categorical_features",
        )
        all_columns = [None] + df.columns.tolist()
        target = st.selectbox(
            "Target / color variable (optional)",
            all_columns,
            format_func=lambda value: "None" if value is None else str(value),
            key="multi_target",
        )
        method = st.selectbox(
            "Correlation method",
            ["pearson", "spearman", "kendall"],
            key="multi_correlation_method",
        )

        filtered_df = df
        filter_options = [None] + df.columns.tolist()
        filter_column = st.selectbox(
            "Optional filter column",
            filter_options,
            format_func=lambda value: "None" if value is None else str(value),
            key="multi_filter_column",
        )
        if filter_column is not None:
            if filter_column in numeric_options:
                values = numeric_values(df[filter_column])
                if len(values) and values.min() < values.max():
                    value_range = st.slider(
                        "Filter numeric values",
                        float(values.min()),
                        float(values.max()),
                        (float(values.min()), float(values.max())),
                        key=f"multi_filter_numeric_{filter_column}",
                    )
                    numeric_filter = pd.to_numeric(df[filter_column], errors="coerce")
                    filtered_df = df.loc[
                        numeric_filter.between(*value_range, inclusive="both")
                    ]
            else:
                options = category_labels(df[filter_column]).value_counts().head(500).index.tolist()
                selected_values = st.multiselect(
                    "Filter categories (leave empty for all)",
                    options,
                    key=f"multi_filter_categories_{filter_column}",
                )
                if selected_values:
                    filtered_df = df.loc[category_labels(df[filter_column]).isin(selected_values)]

    if filtered_df.empty:
        st.warning("The current filters return no rows.")
        return
    st.caption(f"Analyzing {len(filtered_df):,} of {len(df):,} rows.")
    analysis_area = st.radio(
        "Analysis area",
        [
        "Numeric × numeric",
        "Numeric × category",
        "Category × category",
        "Advanced",
        ],
        horizontal=True,
        key="multi_analysis_area",
    )
    if analysis_area == "Numeric × numeric":
        _numeric_relationships(filtered_df, numeric_features, target, method)
    elif analysis_area == "Numeric × category":
        _numeric_by_category(filtered_df, numeric_features, categorical_features)
    elif analysis_area == "Category × category":
        _categorical_relationships(filtered_df, categorical_features)
    else:
        _advanced_analysis(filtered_df, numeric_features, target, method)
