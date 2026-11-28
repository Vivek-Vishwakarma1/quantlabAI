
from pathlib import Path

import pandas as pd

from quantlab.strategies.sma_crossover import (
    generate_sma_signals,
)

from quantlab.strategies.buy_and_hold import (
    generate_buy_and_hold_signals,
)

from quantlab.backtesting.engine import (
    run_backtest,
)

from quantlab.backtesting.risk_engine import (
    run_risk_backtest,
    extract_risk_orders,
)

from quantlab.backtesting.metrics import (
    calculate_performance_metrics,
)

from quantlab.risk.risk_controls import RiskConfig

from quantlab.risk.risk_metrics import (
    calculate_risk_metrics,
)

from quantlab.risk.trade_analytics import (
    reconstruct_completed_trades,
    calculate_trade_metrics,
)


PROJECT_ROOT = Path(__file__).resolve().parents[2]

INPUT_PATH = (
    PROJECT_ROOT
    / "data"
    / "processed"
    / "us_equities_features.parquet"
)

OUTPUT_DIR = (
    PROJECT_ROOT
    / "data"
    / "risk"
    / "experiments"
)


EXPERIMENTS = {

    "SMA_FIXED_STOP": RiskConfig(
        risk_fraction=0.01,
        stop_mode="fixed",
        fixed_stop_pct=0.05,
    ),

    "SMA_ATR_STOP": RiskConfig(
        risk_fraction=0.01,
        stop_mode="atr",
        atr_multiplier=2.0,
    ),

    "SMA_ATR_TRAILING": RiskConfig(
        risk_fraction=0.01,
        stop_mode="atr",
        atr_multiplier=2.0,
        trailing_stop=True,
    ),
}


def run_risk_experiments(
    input_path=INPUT_PATH,
    output_dir=OUTPUT_DIR,
    initial_capital=10_000,
    transaction_cost=0.001,
    slippage=0.0005,
    start_date=None,
    end_date="2021-12-31",
):

    df = pd.read_parquet(input_path)

    df["date"] = pd.to_datetime(
        df["date"], utc=True
    )

    all_results = []
    all_orders = []
    all_metrics = []

    for ticker, group in df.groupby("ticker"):

        signals = generate_sma_signals(group)

        # Common warm-up period for all experiments.
        ready = (
            signals["signal_ready"]
            & signals["atr_14"].notna()
        )

        first_date = signals.loc[
            ready, "date"
        ].min()

        if pd.isna(first_date):
            continue

        signals = signals.loc[
            signals["date"] >= first_date
        ].copy()

        if start_date is not None:

            signals = signals.loc[
                signals["date"]
                >= pd.to_datetime(
                    start_date, utc=True
                )
            ]

        if end_date is not None:

            signals = signals.loc[
                signals["date"]
                <= pd.to_datetime(
                    end_date, utc=True
                )
            ]

        if len(signals) < 2:
            continue

        configurations = {
            "BUY_AND_HOLD": None,
            "SMA_20_50": None,
            **EXPERIMENTS,
        }

        for name, config in configurations.items():

            print(f"Running {ticker} | {name}")

            if config is None:

                strategy_data = signals

                if name == "BUY_AND_HOLD":

                    strategy_data = (
                        generate_buy_and_hold_signals(
                            signals
                        )
                    )

                result = run_backtest(
                    strategy_data,
                    initial_capital=initial_capital,
                    transaction_cost=transaction_cost,
                    slippage=slippage,
                )

                result["strategy"] = name

                result["capital_exposure"] = (
                    result["market_value"]
                    / result["equity"]
                )

                orders = result.loc[
                    result["trade"].isin(
                        ["BUY", "SELL"]
                    ),
                    [
                        "ticker",
                        "strategy",
                        "date",
                        "trade",
                        "traded_shares",
                        "execution_price",
                        "transaction_fee",
                    ],
                ].copy()

                orders["order_sequence"] = 1

            else:

                result = run_risk_backtest(
                    signals,
                    config=config,
                    initial_capital=initial_capital,
                    transaction_cost=transaction_cost,
                    slippage=slippage,
                )

                result["strategy"] = name

                orders = extract_risk_orders(result)

            performance = (
                calculate_performance_metrics(
                    result,
                    initial_capital=initial_capital,
                )
            )

            risk = calculate_risk_metrics(result)

            completed = (
                reconstruct_completed_trades(
                    orders
                )
            )

            trade_metrics = (
                calculate_trade_metrics(
                    completed
                )
            )

            # Count orders from the ledger because
            # one session may contain two orders.
            performance["buy_orders"] = int(
                (orders["trade"] == "BUY").sum()
            )

            performance["sell_orders"] = int(
                (orders["trade"] == "SELL").sum()
            )

            metrics = {
                **performance,
                **risk,
                **trade_metrics,

                "ticker": ticker,
                "strategy": name,

                "start_date": result["date"].min(),
                "end_date": result["date"].max(),

                "average_capital_exposure": (
                    result["capital_exposure"].mean()
                ),

                "stop_exits": int(
                    orders.get(
                        "exit_reason",
                        pd.Series(
                            index=orders.index,
                            dtype="object",
                        ),
                    )
                    .fillna("")
                    .str.startswith("STOP")
                    .sum()
                ),
            }

            all_results.append(result)
            all_orders.append(orders)
            all_metrics.append(metrics)

    if not all_results:
        raise ValueError("No experiments generated")

    results_df = pd.concat(
        all_results, ignore_index=True
    )

    orders_df = pd.concat(
        all_orders, ignore_index=True
    )

    metrics_df = pd.DataFrame(all_metrics)

    completed_df = reconstruct_completed_trades(
        orders_df
    )

    output_dir = Path(output_dir)

    output_dir.mkdir(
        parents=True, exist_ok=True
    )

    results_df.to_parquet(
        output_dir / "experiment_results.parquet",
        index=False,
    )

    orders_df.to_parquet(
        output_dir / "experiment_orders.parquet",
        index=False,
    )

    metrics_df.to_parquet(
        output_dir / "experiment_metrics.parquet",
        index=False,
    )

    completed_df.to_parquet(
        output_dir / "experiment_completed_trades.parquet",
        index=False,
    )

    return results_df, orders_df, metrics_df


if __name__ == "__main__":
    run_risk_experiments()
