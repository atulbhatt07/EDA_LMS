import streamlit as st
import plotly.express as px

def render_visualizations():
    if st.session_state.original_df is None:
        st.info("Upload a CSV or Excel dataset first.")
        return
    if not st.session_state.cleaning_reviewed:
        st.warning("Review Data Cleaning before exploring EDA charts.")
        return
    if not st.session_state.eda_completed:
        st.warning("Complete the EDA review before exploring EDA charts.")
        return

    df = st.session_state.cleaned_df
    numeric = df.select_dtypes(include="number").columns.tolist()
    all_cols = df.columns.tolist()
    if numeric:
        st.markdown("### Correlation heatmap")
        corr = df[numeric].corr(numeric_only=True)
        fig = px.imshow(
            corr,
            text_auto=".2f",
            aspect="auto",
            color_continuous_scale="RdBu_r",
            title="Numeric feature correlations"
        )
        fig.update_layout(template="plotly_dark", paper_bgcolor="rgba(0,0,0,0)")
        st.plotly_chart(fig, use_container_width=True)

    if all_cols and len(df):
        st.markdown("### Explore a column")
        col = st.selectbox("Select a column", all_cols)
        series = df[col]
        if col in numeric:
            c1, c2 = st.columns(2)
            histogram = px.histogram(
                df, x=col, marginal="box", title=f"Distribution of {col}"
            )
            box = px.box(df, y=col, title=f"Box plot of {col}")
            for figure in (histogram, box):
                figure.update_layout(
                    template="plotly_dark",
                    paper_bgcolor="rgba(0,0,0,0)",
                    plot_bgcolor="rgba(0,0,0,0)"
                )
            c1.plotly_chart(histogram, use_container_width=True)
            c2.plotly_chart(box, use_container_width=True)
        else:
            counts = (
                series.astype("string").fillna("(Missing)")
                .value_counts().head(30).rename_axis("Category")
                .reset_index(name="Count")
            )
            c1, c2 = st.columns(2)
            bar = px.bar(counts, x="Category", y="Count", title=f"Top categories: {col}")
            pie = px.pie(
                counts.head(10), names="Category", values="Count",
                title=f"Category share: {col}", hole=.5
            )
            for figure in (bar, pie):
                figure.update_layout(
                    template="plotly_dark",
                    paper_bgcolor="rgba(0,0,0,0)",
                    plot_bgcolor="rgba(0,0,0,0)"
                )
            c1.plotly_chart(bar, use_container_width=True)
            c2.plotly_chart(pie, use_container_width=True)
    elif not all_cols:
        st.info("No columns remain to visualize.")

    if len(numeric) >= 2:
        st.markdown("### Relationship explorer")
        x = st.selectbox("X axis", numeric, index=0)
        y = st.selectbox("Y axis", numeric, index=min(1,len(numeric)-1))
        color = st.selectbox("Color (optional)", ["None"] + all_cols)
        fig = px.scatter(df, x=x, y=y, color=None if color == "None" else color)
        fig.update_layout(template="plotly_dark", paper_bgcolor="rgba(0,0,0,0)")
        st.plotly_chart(fig, use_container_width=True)

    if st.button("Mark EDA chart review complete", type="primary"):
        st.session_state.visualization_reviewed = True
        st.success("EDA chart review complete. Continue to Identify Outliers.")
