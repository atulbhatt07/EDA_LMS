import streamlit as st
import pandas as pd
import plotly.express as px

def render_eda():
    df = st.session_state.original_df
    if df is None:
        st.info("Upload a CSV dataset first."); return
    st.write("This report is calculated from the original uploaded dataset. No data is modified.")
    numeric = df.select_dtypes(include="number")
    if not numeric.empty:
        st.markdown("#### Numerical descriptive statistics")
        desc = numeric.describe().T
        desc["median"] = numeric.median()
        desc["variance"] = numeric.var()
        desc["skewness"] = numeric.skew()
        desc["kurtosis"] = numeric.kurtosis()
        st.dataframe(desc.round(3), use_container_width=True)
    else:
        st.info("No numerical columns were detected.")
    st.markdown("#### Missing value analysis")
    missing = pd.DataFrame({"Missing values": df.isna().sum(), "Missing %": (df.isna().mean()*100).round(2)})
    st.dataframe(missing, use_container_width=True)
    if missing["Missing values"].sum():
        chart = missing[missing["Missing values"] > 0].reset_index(names="Column")
        st.plotly_chart(px.bar(chart, x="Column", y="Missing values", title="Missing values by column"), use_container_width=True)
    st.markdown("#### Duplicate analysis")
    dup = int(df.duplicated().sum())
    st.metric("Duplicate rows", dup, f"{(dup/len(df)*100):.2f}% of rows" if len(df) else "0%")
    if not numeric.empty:
        st.markdown("#### Outlier screening (IQR)")
        rows = []
        for col in numeric:
            q1, q3 = numeric[col].quantile([.25,.75])
            iqr = q3-q1
            count = int(((numeric[col] < q1-1.5*iqr) | (numeric[col] > q3+1.5*iqr)).sum()) if pd.notna(iqr) else 0
            rows.append({"Column": col, "IQR outliers": count})
        st.dataframe(pd.DataFrame(rows), use_container_width=True)
    st.markdown("#### Categorical frequency summaries")
    cats = df.select_dtypes(exclude="number").columns.tolist()
    if not cats: st.info("No categorical columns were detected.")
    for col in cats[:12]:
        with st.expander(f"{col} · {df[col].nunique(dropna=True)} unique values"):
            st.dataframe(df[col].value_counts(dropna=False).head(20).rename("Count").to_frame(), use_container_width=True)
    if st.button("Mark EDA as reviewed", type="primary"):
        st.session_state.eda_completed = True
        st.success("EDA review completed. You can now use the cleaning workspace.")
