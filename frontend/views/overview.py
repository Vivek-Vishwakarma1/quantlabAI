
import streamlit as st

from frontend.data_loader import (
    load_features,
    load_backtest_metrics,
    load_risk_metrics,
    load_experiment_metrics,
)


def render():

    st.title("QuantLab AI")

    st.caption(
        "Quantitative Investment Research Platform"
    )

    features = load_features()
    metrics = load_backtest_metrics()
    risk = load_risk_metrics()
    experiments = load_experiment_metrics()

    st.subheader("Research Overview")

    col1, col2, col3, col4 = st.columns(4)

    col1.metric(
        "Stocks",
        features["ticker"].nunique()
        if not features.empty else 0,
    )

    col2.metric(
        "Market Records",
        f"{len(features):,}",
    )

    col3.metric(
        "Baseline Backtests",
        len(metrics),
    )

    col4.metric(
        "Risk Experiments",
        len(experiments),
    )

    st.divider()

    if not features.empty:

        st.subheader("Available Market Data")

        summary = (
            features.groupby("ticker")
            .agg(
                start_date=("date", "min"),
                end_date=("date", "max"),
                records=("date", "size"),
                latest_close=("close", "last"),
            )
            .reset_index()
        )

        st.dataframe(
            summary,
            hide_index=True,
            use_container_width=True,
        )

    st.subheader("Strategy Performance")

    if metrics.empty:

        st.info("No backtest results available.")

    else:

        columns = [
            "ticker",
            "strategy",
            "cagr",
            "sharpe_ratio",
            "max_drawdown",
            "final_equity",
        ]

        st.dataframe(
            metrics[columns],
            hide_index=True,
            use_container_width=True,
            column_config={
                "cagr": st.column_config.NumberColumn(
                    "CAGR",
                    format="percent",
                ),
                "max_drawdown":
                    st.column_config.NumberColumn(
                        "Maximum Drawdown",
                        format="percent",
                    ),
                "final_equity":
                    st.column_config.NumberColumn(
                        "Final Equity",
                        format="dollar",
                    ),
            },
        )

    st.divider()

    st.subheader("Dataset Status")

    datasets = {
        "Processed market data": features,
        "Backtesting metrics": metrics,
        "Risk metrics": risk,
        "Risk experiments": experiments,
    }

    for name, dataset in datasets.items():

        if dataset.empty:
            st.warning(f"{name}: Not available")
        else:
            st.success(
                f"{name}: {len(dataset):,} records"
            )
