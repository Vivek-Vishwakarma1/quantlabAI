
import numpy as np
import pandas as pd


def calculate_performance_metrics(
    df: pd.DataFrame,
    initial_capital: float = 10_000,
    risk_free_rate: float = 0.0,
) -> dict:
    """
    Calculate performance metrics from backtest results.

    risk_free_rate is an annual decimal rate.
    """

    if df.empty:
        raise ValueError("Backtest results are empty")

    if initial_capital <= 0:
        raise ValueError("Invalid initial capital")

    returns = df["strategy_return"].dropna()
    equity = df["equity"]

    final_equity = float(equity.iloc[-1])

    total_return = (
        final_equity / initial_capital - 1
    )

    # Annualized return using trading sessions
    trading_days = len(returns)
    years = trading_days / 252

    cagr = (
        (final_equity / initial_capital)
        ** (1 / years) - 1
        if years > 0
        else np.nan
    )

    annual_volatility = (
        returns.std() * np.sqrt(252)
    )

    # Convert annual risk-free rate to daily rate
    daily_risk_free = (
        (1 + risk_free_rate) ** (1 / 252) - 1
    )

    excess_returns = returns - daily_risk_free

    daily_std = excess_returns.std()

    sharpe_ratio = (
        excess_returns.mean()
        / daily_std
        * np.sqrt(252)
        if pd.notna(daily_std) and daily_std > 0
        else np.nan
    )

    max_drawdown = float(df["drawdown"].min())

    calmar_ratio = (
        cagr / abs(max_drawdown)
        if max_drawdown < 0
        else np.nan
    )

    return {
        "initial_capital": initial_capital,
        "final_equity": final_equity,
        "total_return": total_return,
        "cagr": cagr,
        "annual_volatility": annual_volatility,
        "sharpe_ratio": sharpe_ratio,
        "max_drawdown": max_drawdown,
        "calmar_ratio": calmar_ratio,
        "buy_orders": int((df["trade"] == "BUY").sum()),
        "sell_orders": int((df["trade"] == "SELL").sum()),
        "total_fees": float(df["transaction_fee"].sum()),
        "market_exposure": float(df["position"].mean()),
    }



def compare_with_benchmark(
    metrics_df: pd.DataFrame,
    strategy_name="SMA_20_50",
    benchmark_name="BUY_AND_HOLD",
) -> pd.DataFrame:

    strategy = metrics_df.loc[
        metrics_df["strategy"] == strategy_name
    ].copy()

    benchmark = metrics_df.loc[
        metrics_df["strategy"] == benchmark_name
    ].copy()

    columns = [
        "ticker",
        "total_return",
        "cagr",
        "sharpe_ratio",
        "max_drawdown",
        "annual_volatility",
        "final_equity",
    ]

    comparison = strategy[columns].merge(
        benchmark[columns],
        on="ticker",
        suffixes=("_strategy", "_benchmark"),
        validate="one_to_one",
    )

    comparison["excess_return"] = (
        comparison["total_return_strategy"]
        - comparison["total_return_benchmark"]
    )

    comparison["excess_cagr"] = (
        comparison["cagr_strategy"]
        - comparison["cagr_benchmark"]
    )

    comparison["sharpe_improvement"] = (
        comparison["sharpe_ratio_strategy"]
        - comparison["sharpe_ratio_benchmark"]
    )

    comparison["drawdown_improvement"] = (
        comparison["max_drawdown_strategy"]
        - comparison["max_drawdown_benchmark"]
    )

    comparison["equity_difference"] = (
        comparison["final_equity_strategy"]
        - comparison["final_equity_benchmark"]
    )

    return comparison
