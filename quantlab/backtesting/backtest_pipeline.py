
from pathlib import Path

import pandas as pd

from quantlab.strategies.sma_crossover import (
    generate_sma_signals,
)

from quantlab.strategies.buy_and_hold import (
    generate_buy_and_hold_signals,
)

from quantlab.backtesting.engine import run_backtest

from quantlab.backtesting.metrics import (
    calculate_performance_metrics,
)


PROJECT_ROOT = Path(__file__).resolve().parents[2]

FEATURE_DATA_PATH = (
    PROJECT_ROOT
    / "data"
    / "processed"
    / "us_equities_features.parquet"
)

OUTPUT_DIR = (
    PROJECT_ROOT / "data" / "backtests"
)


def run_backtest_pipeline(
    input_path=FEATURE_DATA_PATH,
    output_dir=OUTPUT_DIR,
    initial_capital=10_000,
    transaction_cost=0.001,
    slippage=0.0005,
    start_date=None,
    end_date=None,
    fast_window=20,
    slow_window=50,
):
    """
    Evaluate SMA crossover and buy-and-hold
    independently for each ticker.
    """

    input_path = Path(input_path)
    output_dir = Path(output_dir)

    if not input_path.exists():
        raise FileNotFoundError(
            f"Feature data not found: {input_path}"
        )

    df = pd.read_parquet(input_path)

    if df.empty:
        raise ValueError("Feature dataset is empty")

    df["date"] = pd.to_datetime(
        df["date"], utc=True
    )

    df = df.sort_values(
        ["ticker", "date"]
    ).reset_index(drop=True)

    all_results = []
    all_metrics = []

    for ticker, ticker_df in df.groupby("ticker"):

        print(f"\nBacktesting {ticker}...")

        # Generate signals before date filtering
        # to preserve historical indicator warm-up
        strategy_df = generate_sma_signals(
            ticker_df,
            fast_window=fast_window,
            slow_window=slow_window,
        )

        # Begin after the indicators are available
        first_valid_date = strategy_df.loc[
            strategy_df["signal_ready"], "date"
        ].min()

        if pd.isna(first_valid_date):
            print(f"Skipping {ticker}: insufficient history")
            continue

        strategy_df = strategy_df.loc[
            strategy_df["date"] >= first_valid_date
        ].copy()

        # Optional evaluation window
        if start_date is not None:
            strategy_df = strategy_df.loc[
                strategy_df["date"]
                >= pd.to_datetime(start_date, utc=True)
            ]

        if end_date is not None:
            strategy_df = strategy_df.loc[
                strategy_df["date"]
                <= pd.to_datetime(end_date, utc=True)
            ]

        if len(strategy_df) < 2:
            print(f"Skipping {ticker}: insufficient rows")
            continue

        benchmark_df = generate_buy_and_hold_signals(
            strategy_df
        )

        strategies = {
            f"SMA_{fast_window}_{slow_window}": strategy_df,
            "BUY_AND_HOLD": benchmark_df,
        }

        for strategy_name, signal_df in strategies.items():

            result = run_backtest(
                signal_df,
                initial_capital=initial_capital,
                transaction_cost=transaction_cost,
                slippage=slippage,
            )

            result["strategy"] = strategy_name

            metrics = calculate_performance_metrics(
                result,
                initial_capital=initial_capital,
            )

            metrics.update({
                "ticker": ticker,
                "strategy": strategy_name,
                "start_date": result["date"].min(),
                "end_date": result["date"].max(),
                "trading_days": len(result),
                "transaction_cost": transaction_cost,
                "slippage": slippage,
                "currency": "USD",
            })

            all_results.append(result)
            all_metrics.append(metrics)

            print(
                f"{strategy_name}: "
                f"Return = {metrics['total_return']:.2%}, "
                f"Sharpe = {metrics['sharpe_ratio']:.2f}"
            )

    if not all_results:
        raise ValueError("No backtests were generated")

    results_df = pd.concat(
        all_results, ignore_index=True
    )

    metrics_df = pd.DataFrame(all_metrics)

    trades_df = results_df.loc[
        results_df["trade"].isin(["BUY", "SELL"])
    ].copy()

    output_dir.mkdir(
        parents=True, exist_ok=True
    )

    results_df.to_parquet(
        output_dir / "backtest_results.parquet",
        index=False,
    )

    metrics_df.to_parquet(
        output_dir / "backtest_metrics.parquet",
        index=False,
    )

    trades_df.to_parquet(
        output_dir / "trade_history.parquet",
        index=False,
    )

    print("\nBacktesting completed")
    print(f"Daily records: {len(results_df):,}")
    print(f"Performance records: {len(metrics_df):,}")
    print(f"Executed orders: {len(trades_df):,}")
    print(f"Output directory: {output_dir}")

    return results_df, metrics_df, trades_df


if __name__ == "__main__":
    run_backtest_pipeline()
