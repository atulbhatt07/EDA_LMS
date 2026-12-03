import streamlit as st
import plotly.express as px

def render_visualizations():
    df = st.session_state.original_df
    if df is None:
        st.info("Upload a CSV dataset first."); return
    numeric = df.select_dtypes(include="number").columns.tolist()
    all_cols = df.columns.tolist()
    if numeric:
        st.markdown("#### Correlation heatmap")
        corr = df[numeric].corr(numeric_only=True)
        st.plotly_chart(px.imshow(corr, text_auto=".2f", aspect="auto", color_continuous_scale="RdBu_r"), use_container_width=True)
    st.markdown("#### Explore a column")
    col = st.selectbox("Select a column", all_cols)
    series = df[col]
    if col in numeric:
        c1,c2 = st.columns(2)
        c1.plotly_chart(px.histogram(df, x=col, marginal="box", title=f"Distribution of {col}"), use_container_width=True)
        c2.plotly_chart(px.box(df, y=col, title=f"Box plot of {col}"), use_container_width=True)
    else:
        counts = series.astype("string").fillna("(Missing)").value_counts().head(30).rename_axis("Category").reset_index(name="Count")
        c1,c2 = st.columns(2)
        c1.plotly_chart(px.bar(counts, x="Category", y="Count", title=f"Top categories: {col}"), use_container_width=True)
        c2.plotly_chart(px.pie(counts.head(10), names="Category", values="Count", title=f"Category share: {col}"), use_container_width=True)
    if len(numeric) >= 2:
        st.markdown("#### Scatter plot")
        x = st.selectbox("X axis", numeric, index=0)
        y = st.selectbox("Y axis", numeric, index=min(1,len(numeric)-1))
        color = st.selectbox("Color (optional)", ["None"] + all_cols)
        fig = px.scatter(df, x=x, y=y, color=None if color == "None" else color)
        st.plotly_chart(fig, use_container_width=True)
