import streamlit as st

def render_overview():
    df = st.session_state.original_df
    if df is None:
        st.info("Upload a CSV or Excel dataset first.")
        return
    numeric = df.select_dtypes(include="number").columns.tolist()
    categorical = df.select_dtypes(exclude="number").columns.tolist()
    a,b,c,d = st.columns(4)
    a.metric("Rows", f"{len(df):,}")
    b.metric("Columns", f"{len(df.columns):,}")
    c.metric("Missing cells", f"{int(df.isna().sum().sum()):,}")
    d.metric("Duplicate rows", f"{int(df.duplicated().sum()):,}")
    st.markdown("#### Column types")
    x,y = st.columns(2)
    x.write(f"**Numerical ({len(numeric)})**")
    x.write(", ".join(map(str,numeric)) or "None")
    y.write(f"**Categorical / other ({len(categorical)})**")
    y.write(", ".join(map(str,categorical)) or "None")
    st.markdown("#### First 5 rows")
    st.dataframe(df.head(), use_container_width=True)
    st.markdown("#### Last 5 rows")
    st.dataframe(df.tail(), use_container_width=True)
    st.markdown("#### Data types and missing values")
    info = df.dtypes.astype(str).rename("Data type").to_frame()
    info["Missing values"] = df.isna().sum()
    info["Missing %"] = (df.isna().mean()*100).round(2)
    st.dataframe(info, use_container_width=True)
    st.caption(f"Approximate in-memory DataFrame size: {df.memory_usage(deep=True).sum()/1024**2:.2f} MB")
