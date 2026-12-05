from __future__ import annotations

from typing import overload

import numpy as np
import pandas as pd
import plotly.graph_objects as go

MAX_CHART_ROWS = 20_000
MAX_STAT_SAMPLE = 5_000


def get_working_dataframe(
    original: pd.DataFrame | None,
    cleaned: pd.DataFrame | None,
) -> pd.DataFrame | None:
    if original is None:
        return None
    return cleaned if cleaned is not None else original


def numeric_values(series: pd.Series) -> pd.Series:
    values = pd.to_numeric(series, errors="coerce")
    values = values.replace([np.inf, -np.inf], np.nan)
    return values.dropna()


def datetime_values(series: pd.Series) -> pd.Series:
    return pd.to_datetime(series, format="mixed", errors="coerce", utc=True)


def category_labels(series: pd.Series) -> pd.Series:
    return series.astype("string").fillna("(Missing)")


def classify_columns(df: pd.DataFrame) -> dict[str, list[object]]:
    result: dict[str, list[object]] = {
        "numerical": [],
        "categorical": [],
        "datetime": [],
        "other": [],
    }

    for column in df.columns:
        series = df[column]
        if pd.api.types.is_bool_dtype(series.dtype):
            result["categorical"].append(column)
        elif pd.api.types.is_datetime64_any_dtype(series.dtype):
            result["datetime"].append(column)
        elif pd.api.types.is_numeric_dtype(series.dtype):
            result["numerical"].append(column)
        elif series.dropna().empty:
            result["other"].append(column)
        else:
            values = series.dropna()
            numeric = pd.to_numeric(values, errors="coerce")
            if numeric.notna().mean() >= 0.9:
                result["numerical"].append(column)
                continue

            parsed_dates = datetime_values(values)
            if parsed_dates.notna().mean() >= 0.9:
                result["datetime"].append(column)
            else:
                result["categorical"].append(column)

    return result


@overload
def sample_frame(
    frame: pd.DataFrame,
    max_rows: int = MAX_CHART_ROWS,
) -> pd.DataFrame: ...


@overload
def sample_frame(
    frame: pd.Series,
    max_rows: int = MAX_CHART_ROWS,
) -> pd.Series: ...


def sample_frame(
    frame: pd.DataFrame | pd.Series,
    max_rows: int = MAX_CHART_ROWS,
) -> pd.DataFrame | pd.Series:
    if max_rows < 1:
        raise ValueError("max_rows must be greater than zero.")
    if len(frame) <= max_rows:
        return frame
    return frame.sample(n=max_rows, random_state=42)


def plotly_dark(fig: go.Figure, title: str | None = None) -> go.Figure:
    fig.update_layout(
        template="plotly_dark",
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        margin={"l": 18, "r": 18, "t": 55, "b": 18},
        font={"color": "#dbe6f5"},
    )
    if title is not None:
        fig.update_layout(title=title)
    return fig
