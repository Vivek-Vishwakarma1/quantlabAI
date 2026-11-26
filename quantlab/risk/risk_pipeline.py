
from pathlib import Path

import pandas as pd

from quantlab.risk.risk_metrics import (
    calculate_risk_metrics,
    calculate_drawdown_duration,
    rolling_sharpe_ratio,
)

from quantlab.risk.trade_analytics import (
    reconstruct_completed_trades,
    calculate_trade_metrics,
)


PROJECT_ROOT = Path(__file__).resolve().parents[2]

BACKTEST_DIR = (
    PROJECT_ROOT / "data" / "backtests"
)

RISK_DIR = (
    PROJECT_ROOT / "data" / "risk"
)


def run_risk_pipeline(
    backtest_dir=BACKTEST_DIR,
    output_dir=RISK_DIR,
    risk_free_rate=0.0,
    rolling_window=63,
):

    backtest_dir = Path(backtest_dir)
    output_dir = Path(output_dir)

    results = pd.read_parquet(
        backtest_dir / "backtest_results.parquet"
    )

    orders = pd.read_parquet(
        backtest_dir / "trade_history.parquet"
    )

    if results.empty:
        raise ValueError("Backtest results are empty")

    results["date"] = pd.to_datetime(
        results["date"], utc=True
    )

    orders["date"] = pd.to_datetime(
        orders["date"], utc=True
    )

    keys = ["ticker", "strategy", "date"]

    if results.duplicated(keys).any():
        raise ValueError("Duplicate backtest records")

    # Verify that the order history belongs
    # to the supplied backtest results.
    order_columns = keys + [
        "trade",
        "traded_shares",
        "execution_price",
        "transaction_fee",
    ]

    expected_orders = results.loc[
        results["trade"].isin(["BUY", "SELL"]),
        order_columns,
    ]

    pd.testing.assert_frame_equal(
        expected_orders.sort_values(keys)
        .reset_index(drop=True),

        orders[order_columns].sort_values(keys)
        .reset_index(drop=True),

        check_dtype=False,
        check_exact=False,
        rtol=1e-9,
        atol=1e-10,
    )

    completed_trades = reconstruct_completed_trades(
        orders
    )

    all_risk_metrics = []
    all_trade_metrics = []
    all_rolling_metrics = []

    for (ticker, strategy), group in results.groupby(
        ["ticker", "strategy"]
    ):

        group = group.sort_values(
            "date"
        ).reset_index(drop=True)

        print(f"Analyzing {ticker} | {strategy}")

        # 1. Risk metrics
        risk_metrics = calculate_risk_metrics(
            group,
            risk_free_rate=risk_free_rate,
        )

        risk_metrics.update({
            "ticker": ticker,
            "strategy": strategy,
            "start_date": group["date"].min(),
            "end_date": group["date"].max(),
            "risk_free_rate": risk_free_rate,
        })

        all_risk_metrics.append(risk_metrics)

        # 2. Trade metrics
        ticker_trades = completed_trades.loc[
            (completed_trades["ticker"] == ticker)
            & (completed_trades["strategy"] == strategy)
        ]

        trade_metrics = calculate_trade_metrics(
            ticker_trades
        )

        trade_metrics.update({
            "ticker": ticker,
            "strategy": strategy,

            "open_positions": int(
                group["position"].iloc[-1]
            ),

            "total_orders": int(
                group["trade"]
                .isin(["BUY", "SELL"])
                .sum()
            ),

            "total_order_fees": float(
                group["transaction_fee"].sum()
            ),
        })

        all_trade_metrics.append(trade_metrics)

        # 3. Rolling risk metrics
        rolling = group[[
            "date",
            "ticker",
            "strategy",
            "equity",
            "drawdown",
            "strategy_return",
        ]].copy()

        returns = group["strategy_return"].copy()

        # Remove artificial first-session return.
        returns.iloc[0] = float("nan")

        rolling["rolling_sharpe"] = (
            rolling_sharpe_ratio(
                returns,
                window=rolling_window,
                risk_free_rate=risk_free_rate,
            )
        )

        rolling["rolling_volatility"] = (
            returns.rolling(
                rolling_window
            ).std() * (252 ** 0.5)
        )

        rolling["drawdown_duration"] = (
            calculate_drawdown_duration(
                group["drawdown"]
            )
        )

        all_rolling_metrics.append(rolling)

    risk_df = pd.DataFrame(all_risk_metrics)

    trade_df = pd.DataFrame(all_trade_metrics)

    rolling_df = pd.concat(
        all_rolling_metrics,
        ignore_index=True,
    )

    output_dir.mkdir(
        parents=True, exist_ok=True
    )

    risk_df.to_parquet(
        output_dir / "risk_metrics.parquet",
        index=False,
    )

    trade_df.to_parquet(
        output_dir / "trade_metrics.parquet",
        index=False,
    )

    completed_trades.to_parquet(
        output_dir / "completed_trades.parquet",
        index=False,
    )

    rolling_df.to_parquet(
        output_dir / "rolling_risk_metrics.parquet",
        index=False,
    )

    print("\nRisk analysis completed")
    print(f"Risk records: {len(risk_df)}")
    print(f"Trade metric records: {len(trade_df)}")
    print(f"Completed trades: {len(completed_trades)}")
    print(f"Rolling risk records: {len(rolling_df)}")

    return (
        risk_df,
        trade_df,
        completed_trades,
        rolling_df,
    )


if __name__ == "__main__":
    run_risk_pipeline()
