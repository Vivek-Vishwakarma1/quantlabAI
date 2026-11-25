
from pathlib import Path

import pandas as pd
import plotly.express as px


PROJECT_ROOT = Path(__file__).resolve().parents[2]

RESULTS_PATH = (
    PROJECT_ROOT
    / "data"
    / "backtests"
    / "backtest_results.parquet"
)


def plot_equity_curve(df, ticker):

    ticker_df = df.loc[
        df["ticker"] == ticker
    ].copy()

    if ticker_df.empty:
        raise ValueError(f"Ticker not found: {ticker}")

    ticker_df = ticker_df.sort_values(
        ["strategy", "date"]
    )

    fig = px.line(
        ticker_df,
        x="date",
        y="equity",
        color="strategy",
        title=f"{ticker} - Strategy vs Buy and Hold",
        labels={
            "date": "Date",
            "equity": "Portfolio Value (USD)",
            "strategy": "Strategy",
        },
        template="plotly_white",
    )

    fig.update_layout(
        hovermode="x unified"
    )

    return fig


def plot_drawdown(df, ticker):

    ticker_df = df.loc[
        df["ticker"] == ticker
    ].copy()

    if ticker_df.empty:
        raise ValueError(f"Ticker not found: {ticker}")

    ticker_df = ticker_df.sort_values(
        ["strategy", "date"]
    )

    fig = px.line(
        ticker_df,
        x="date",
        y="drawdown",
        color="strategy",
        title=f"{ticker} - Historical Drawdown",
        template="plotly_white",
    )

    fig.update_yaxes(
        tickformat=".0%"
    )

    fig.update_layout(
        hovermode="x unified"
    )

    return fig


def plot_trade_signals(df, ticker, strategy="SMA_20_50"):

    ticker_df = df.loc[
        (df["ticker"] == ticker)
        & (df["strategy"] == strategy)
    ].copy()

    if ticker_df.empty:
        raise ValueError("No matching backtest")

    ticker_df = ticker_df.sort_values("date")

    fig = px.line(
        ticker_df,
        x="date",
        y="close",
        title=f"{ticker} - Executed Trades",
        template="plotly_white",
    )

    for trade, color, symbol in [
        ("BUY", "green", "triangle-up"),
        ("SELL", "red", "triangle-down"),
    ]:

        trades = ticker_df.loc[
            ticker_df["trade"] == trade
        ]

        fig.add_scatter(
            x=trades["date"],
            y=trades["execution_price"],
            mode="markers",
            name=trade,
            marker={
                "color": color,
                "symbol": symbol,
                "size": 10,
            },
        )

    return fig


if __name__ == "__main__":

    df = pd.read_parquet(RESULTS_PATH)

    plot_equity_curve(df, "NVDA").show()
    plot_drawdown(df, "NVDA").show()
    plot_trade_signals(df, "NVDA").show()
