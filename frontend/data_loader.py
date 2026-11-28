
from pathlib import Path

import pandas as pd
import streamlit as st


PROJECT_ROOT = Path(__file__).resolve().parents[1]

DATA_DIR = PROJECT_ROOT / "data"
DOCS_DIR = PROJECT_ROOT / "docs"


'''
Why include modified_time?
Streamlit caches the loaded DataFrame to avoid reading the Parquet file every time you interact with the dashboard.

However, if you rerun your feature pipeline and add new columns, Streamlit needs to recognize that the underlying file has changed.

By including the file modification timestamp in the cache key, we ensure the dataset is reloaded when the Parquet file is updated. 
This also helps prevent the stale-data problem you recently encountered with ATR.
'''

@st.cache_data(show_spinner=False)
def _read_parquet(
    file_path: str,
    modified_time: int,
) -> pd.DataFrame:

    return pd.read_parquet(file_path)


def load_dataset(
    relative_path: str,
) -> pd.DataFrame:

    path = DATA_DIR / relative_path

    if not path.exists():
        return pd.DataFrame()

    return _read_parquet(
        str(path),
        path.stat().st_mtime_ns,
    )


def load_features() -> pd.DataFrame:

    return load_dataset(
        "processed/us_equities_features.parquet"
    )


def load_backtest_metrics() -> pd.DataFrame:

    return load_dataset(
        "backtests/backtest_metrics.parquet"
    )


def load_backtest_results() -> pd.DataFrame:

    return load_dataset(
        "backtests/backtest_results.parquet"
    )


def load_risk_metrics() -> pd.DataFrame:

    return load_dataset(
        "risk/risk_metrics.parquet"
    )


def load_trade_metrics() -> pd.DataFrame:

    return load_dataset(
        "risk/trade_metrics.parquet"
    )


def load_experiment_metrics() -> pd.DataFrame:

    return load_dataset(
        "risk/experiments/experiment_metrics.parquet"
    )
