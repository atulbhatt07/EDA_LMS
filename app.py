import streamlit as st
from datetime import datetime
import plotly.express as px

from modules.upload import render_upload
from modules.eda import (
    render_eda_landing,
    render_outlier_analysis,
    render_statistical_summary,
)
from modules.univariate import render_univariate_analysis
from modules.multivariate import render_multivariate_analysis
from modules.data_quality import render_data_quality_report, render_missing_values_analysis
from modules.insights import render_ai_insights
from modules.cleaning import render_cleaning, render_transformations
from modules.comparison import render_comparison
from modules.report import render_downloads
from utils.helpers import apply_theme
from modules.analysis_utils import classify_columns, numeric_values, sample_frame


# --------------------------------------------------
# PAGE CONFIGURATION
# --------------------------------------------------

st.set_page_config(
    page_title="SmartEDA | Analytics Workspace",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

apply_theme()


# --------------------------------------------------
# SESSION STATE
# --------------------------------------------------

def initialize_state():
    defaults = {
        "original_df": None,
        "cleaned_df": None,
        "filename": None,
        "eda_completed": False,
        "visualization_reviewed": False,
        "outliers_reviewed": False,
        "cleaning_reviewed": False,
        "transformations_reviewed": False,
        "cleaning_log": [],
        "active_page": "Overview"
    }

    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value


initialize_state()


# --------------------------------------------------
# NAVIGATION
# --------------------------------------------------

pages = {
    "Overview": "overview",
    "Data Collection": "upload",
    "EDA": "eda",
    "Univariate Analysis": "univariate",
    "Multivariate Analysis": "multivariate",
    "Statistical Summary": "statistics",
    "Missing Values": "missing",
    "Data Quality": "quality",
    "Rule-based Insights": "insights",
    "Data Cleaning": "cleaning",
    "Outlier Detection": "outliers",
    "Data Transformation": "transformation",
    "Before & After": "comparison",
    "Communicate Results": "reports",
}

navigation_groups = {
    "WORKSPACE": ["Overview", "Data Collection"],
    "EDA": [
        "EDA",
        "Univariate Analysis",
        "Multivariate Analysis",
        "Statistical Summary",
        "Missing Values",
        "Data Quality",
        "Rule-based Insights",
    ],
    "PREPARE": ["Data Cleaning", "Outlier Detection", "Data Transformation"],
    "RESULTS": ["Before & After", "Communicate Results"],
}


def render_workflow():
    completed = [
        st.session_state.original_df is not None,
        st.session_state.cleaning_reviewed,
        st.session_state.eda_completed,
        st.session_state.visualization_reviewed,
        st.session_state.outliers_reviewed,
        st.session_state.transformations_reviewed,
        False
    ]
    next_step = next((index for index, done in enumerate(completed) if not done), 6)
    labels = [
        ("Data Collection", "Upload and validate CSV or Excel data"),
        ("Data Cleaning", "Review missing values and duplicates"),
        ("EDA", "Profile features and inspect their distributions"),
        ("Relationships & insights", "Explore associations and patterns"),
        ("Identify Outliers", "Screen numeric columns with IQR"),
        ("Data Transformation", "Apply and document transformations"),
        ("Communicate Results", "Compare, summarize, and export")
    ]

    def card(index):
        title, description = labels[index]
        status = "DONE" if completed[index] else (
            "NEXT" if index == next_step else "LATER"
        )
        state = "complete" if completed[index] else (
            "current" if index == next_step else "upcoming"
        )
        return (
            f'<div class="workflow-step {state}">'
            f'<div class="workflow-step-top"><span class="workflow-number">'
            f'{index + 1:02}</span><span class="workflow-status">{status}</span></div>'
            f'<div class="workflow-title">{title}</div>'
            f'<div class="workflow-description">{description}</div></div>'
        )

    markup = (
        '<div class="workflow-map" aria-label="Exploratory data analysis workflow">'
        f'<div class="workflow-cell" style="grid-column:1;grid-row:1">{card(0)}</div>'
        '<div class="workflow-arrow right" style="grid-column:2;grid-row:1">→</div>'
        f'<div class="workflow-cell" style="grid-column:3;grid-row:1">{card(1)}</div>'
        '<div class="workflow-arrow right" style="grid-column:4;grid-row:1">→</div>'
        f'<div class="workflow-cell" style="grid-column:5;grid-row:1">{card(2)}</div>'
        '<div class="workflow-arrow right" style="grid-column:6;grid-row:1">→</div>'
        f'<div class="workflow-cell" style="grid-column:7;grid-row:1">{card(3)}</div>'
        '<div class="workflow-arrow down" style="grid-column:7;grid-row:2">↓</div>'
        f'<div class="workflow-cell" style="grid-column:7;grid-row:3">{card(4)}</div>'
        '<div class="workflow-arrow left" style="grid-column:6;grid-row:3">←</div>'
        f'<div class="workflow-cell" style="grid-column:5;grid-row:3">{card(5)}</div>'
        '<div class="workflow-arrow left" style="grid-column:4;grid-row:3">←</div>'
        f'<div class="workflow-cell" style="grid-column:3;grid-row:3">{card(6)}</div>'
        '</div>'
    )
    st.markdown(markup, unsafe_allow_html=True)


# --------------------------------------------------
# SIDEBAR
# --------------------------------------------------

with st.sidebar:

    st.markdown("""
    <div style="padding:5px 5px 22px 5px">
        <div style="display:flex;align-items:center;gap:11px">
            <div style="
                background:linear-gradient(135deg,#477cff,#9865ed);
                width:42px;height:42px;border-radius:13px;
                display:flex;align-items:center;
                justify-content:center;font-size:22px;
                box-shadow:0 5px 20px #477cff35">
                ◈
            </div>
            <div>
                <div style="font-size:21px;font-weight:800;color:#f1f5ff">
                    SmartEDA
                </div>
                <div style="font-size:10px;color:#91a4c4;letter-spacing:1.4px">
                    INTELLIGENCE PLATFORM
                </div>
            </div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    if st.session_state.active_page not in pages:
        st.session_state.active_page = "Overview"

    for group, options in navigation_groups.items():
        st.markdown(
            f"<div style='font-size:10px;color:#71829f;font-weight:700;"
            f"letter-spacing:1.5px;padding:9px 0 6px'>{group}</div>",
            unsafe_allow_html=True,
        )
        for option in options:
            if st.button(
                option,
                key=f"navigation_{pages[option]}",
                type="primary" if st.session_state.active_page == option else "secondary",
                use_container_width=True,
            ):
                st.session_state.active_page = option
                st.rerun()

    st.divider()

    if st.session_state.original_df is not None:
        st.markdown("**CURRENT DATASET**")
        st.caption(f"📄 {st.session_state.filename}")
        st.caption(
            f"{len(st.session_state.original_df):,} rows · "
            f"{len(st.session_state.original_df.columns):,} columns"
        )

    st.markdown("<br>", unsafe_allow_html=True)

    if st.button("↻  New Analysis", use_container_width=True):
        for key in [
            "original_df", "cleaned_df", "filename",
            "eda_completed", "visualization_reviewed", "outliers_reviewed",
            "cleaning_reviewed", "transformations_reviewed", "cleaning_log"
        ]:
            st.session_state[key] = (
                [] if key == "cleaning_log"
                else False if key in [
                    "eda_completed", "visualization_reviewed", "outliers_reviewed",
                    "cleaning_reviewed", "transformations_reviewed"
                ]
                else None
            )
        st.session_state.active_page = "Overview"
        st.rerun()

    st.markdown("""
    <div style="position:relative;margin-top:35px;padding:13px;
    background:#111d30;border:1px solid #263957;border-radius:12px">
        <div style="font-size:12px;color:#dce7ff;font-weight:650">
            SmartEDA Workspace
        </div>
        <div style="font-size:10px;color:#8194b5;margin-top:5px">
            Automated data intelligence
        </div>
        <div style="font-size:10px;color:#61d6b1;margin-top:10px">
            ● Application ready
        </div>
    </div>
    """, unsafe_allow_html=True)


# --------------------------------------------------
# TOP NAVIGATION
# --------------------------------------------------

top1, top2 = st.columns([5, 1])

with top1:
    st.markdown(
        "<div style='font-size:12px;color:#8ea1c0'>"
        "SMARTEDA / ANALYTICS WORKSPACE"
        "</div>",
        unsafe_allow_html=True
    )

with top2:
    st.markdown(
        f"<div style='text-align:right;color:#9aabc5;font-size:12px'>"
        f"{datetime.now().strftime('%d %b %Y')}</div>",
        unsafe_allow_html=True
    )

st.markdown("---")


# --------------------------------------------------
# PAGE ROUTING
# --------------------------------------------------

page = pages[st.session_state.active_page]


if page == "overview":

    st.markdown("""
    <div class="hero-card">
        <div class="hero-eyebrow">DATA INTELLIGENCE WORKSPACE</div>
        <div class="hero-title">From raw data to clear decisions.</div>
        <div class="hero-description">
            Follow a guided, transparent analysis workflow. Your source file
            stays unchanged while you review and transform a working copy.
        </div>
    </div>
    """, unsafe_allow_html=True)

    st.markdown("### Your EDA workflow")
    render_workflow()

    if st.session_state.original_df is None:

        left, right = st.columns([3, 1])

        with left:
            st.markdown("### 01 · Collect your data")
            st.write(
                "Upload a CSV or Excel file to start the first step. SmartEDA validates the "
                "file and creates a separate working copy for analysis."
            )
            render_upload()

        with right:
            st.markdown("### Built for careful analysis")
            st.markdown(
                "- Source data is preserved\n"
                "- Cleaning actions are logged\n"
                "- Charts use the working dataset\n"
                "- Reports summarize both versions"
            )

    else:

        df = st.session_state.cleaned_df
        if df is None:
            df = st.session_state.original_df

        column_kinds = classify_columns(df)
        numeric_count = len(column_kinds["numerical"])
        categorical_count = (
            len(column_kinds["categorical"])
            + len(column_kinds["datetime"])
            + len(column_kinds["other"])
        )

        st.markdown("### Working dataset")
        st.caption(
            f"Currently analyzing {st.session_state.filename} · "
            f"{numeric_count} numerical and {categorical_count} categorical columns"
        )
        a, b, c, d = st.columns(4)
        a.metric("Rows", f"{len(df):,}")
        b.metric("Columns", f"{len(df.columns):,}")
        c.metric("Missing cells", f"{int(df.isna().sum().sum()):,}")
        d.metric("Duplicate rows", f"{int(df.duplicated().sum()):,}")

        st.markdown("### Data quality and structure")
        chart_left, chart_right = st.columns(2)
        with chart_left:
            missing = df.isna().sum().rename("Missing cells").rename_axis("Column").reset_index()
            missing = missing[missing["Missing cells"] > 0].sort_values("Missing cells")
            if missing.empty:
                st.success("No missing values in the working dataset.")
            else:
                fig = px.bar(
                    missing,
                    x="Missing cells",
                    y="Column",
                    orientation="h",
                    title="Missing values by column",
                    color="Missing cells",
                    color_continuous_scale=["#58d6b2", "#f4b860", "#ef6f83"]
                )
                fig.update_layout(
                    template="plotly_dark",
                    paper_bgcolor="rgba(0,0,0,0)",
                    plot_bgcolor="rgba(0,0,0,0)",
                    coloraxis_showscale=False,
                    margin=dict(l=12, r=12, t=55, b=12)
                )
                st.plotly_chart(fig, use_container_width=True)

        with chart_right:
            type_mix = {
                "Numerical": numeric_count,
                "Categorical / other": categorical_count
            }
            type_mix = {kind: count for kind, count in type_mix.items() if count}
            if type_mix:
                fig = px.pie(
                    names=list(type_mix),
                    values=list(type_mix.values()),
                    hole=.68,
                    title="Column type mix",
                    color_discrete_sequence=["#638cff", "#39c6e8"]
                )
                fig.update_traces(textinfo="label+value", textfont_size=12)
                fig.update_layout(
                    template="plotly_dark",
                    paper_bgcolor="rgba(0,0,0,0)",
                    plot_bgcolor="rgba(0,0,0,0)",
                    showlegend=False,
                    margin=dict(l=12, r=12, t=55, b=12)
                )
                st.plotly_chart(fig, use_container_width=True)

        st.markdown("### Explore the data")
        explore_left, explore_right = st.columns([1.2, 1])
        with explore_left:
            if numeric_count:
                numeric_columns = column_kinds["numerical"]
                selected_numeric = st.selectbox(
                    "Numeric column",
                    numeric_columns,
                    key="dashboard_numeric_column"
                )
                chart_df = sample_frame(
                    numeric_values(df[selected_numeric]).to_frame(name=str(selected_numeric))
                )
                if chart_df.empty:
                    st.info("No finite numeric values are available for this feature.")
                else:
                    fig = px.histogram(
                        chart_df,
                        x=str(selected_numeric),
                        marginal="box",
                        title=f"Distribution of {selected_numeric}",
                        color_discrete_sequence=["#638cff"]
                    )
                    fig.update_layout(
                        template="plotly_dark",
                        paper_bgcolor="rgba(0,0,0,0)",
                        plot_bgcolor="rgba(0,0,0,0)",
                        margin=dict(l=12, r=12, t=55, b=12)
                    )
                    st.plotly_chart(fig, use_container_width=True)
            elif categorical_count:
                selected_column = st.selectbox(
                    "Categorical column",
                    column_kinds["categorical"] + column_kinds["datetime"] + column_kinds["other"],
                    key="dashboard_category_column"
                )
                category_counts = (
                    df[selected_column].astype("string").fillna("(Missing)")
                    .value_counts().head(12).rename_axis("Category").reset_index(name="Rows")
                )
                fig = px.bar(
                    category_counts,
                    x="Rows",
                    y="Category",
                    orientation="h",
                    title=f"Most common values in {selected_column}",
                    color_discrete_sequence=["#638cff"]
                )
                fig.update_layout(
                    template="plotly_dark",
                    paper_bgcolor="rgba(0,0,0,0)",
                    plot_bgcolor="rgba(0,0,0,0)",
                    margin=dict(l=12, r=12, t=55, b=12)
                )
                st.plotly_chart(fig, use_container_width=True)
            else:
                st.info("No columns are available to visualize.")

        with explore_right:
            st.markdown("#### Preview")
            st.dataframe(df.head(10), use_container_width=True, height=360)

        st.markdown("### Continue the workflow")
        a, b, c = st.columns(3)
        if a.button("Review data cleaning", use_container_width=True):
            st.session_state.active_page = "Data Cleaning"
            st.rerun()
        if b.button("Open EDA", use_container_width=True):
            st.session_state.active_page = "EDA"
            st.rerun()
        if c.button("Explore relationships", use_container_width=True):
            st.session_state.active_page = "Multivariate Analysis"
            st.rerun()


elif page == "upload":
    st.markdown("## 01 · Data Collection")
    st.write("Import and validate the CSV or Excel dataset that you want to analyze.")
    render_upload()

elif page == "cleaning":
    st.markdown("## 02 · Data Cleaning")
    render_cleaning()

elif page == "eda":
    st.markdown("## 03 · EDA")
    render_eda_landing()

elif page == "univariate":
    st.markdown("## Univariate Analysis")
    render_univariate_analysis()

elif page == "multivariate":
    st.markdown("## Multivariate Analysis")
    render_multivariate_analysis()

elif page == "statistics":
    st.markdown("## Statistical Summary")
    render_statistical_summary()

elif page == "missing":
    st.markdown("## Missing Values")
    render_missing_values_analysis()

elif page == "quality":
    st.markdown("## Data Quality")
    render_data_quality_report()

elif page == "insights":
    st.markdown("## Rule-based Insights")
    render_ai_insights()

elif page == "outliers":
    st.markdown("## 05 · Identify Outliers")
    render_outlier_analysis()

elif page == "transformation":
    st.markdown("## 06 · Data Transformation")
    render_transformations()

elif page == "comparison":
    st.markdown("## Before & After Comparison")
    render_comparison()

elif page == "reports":
    st.markdown("## 07 · Communicate Results")
    render_downloads()


# --------------------------------------------------
# FOOTER
# --------------------------------------------------

st.markdown("---")

st.markdown("""
<div style="text-align:center;color:#657793;font-size:11px;padding:10px">
    SMARTEDA · AUTOMATED EXPLORATORY DATA ANALYSIS
    <br><br>
    Built with Python · Streamlit · Pandas · Plotly
</div>
""", unsafe_allow_html=True)
