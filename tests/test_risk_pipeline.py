
import pandas as pd

from quantlab.backtesting.engine import (
    run_backtest,
)

from quantlab.risk.risk_pipeline import (
    run_risk_pipeline,
)


def test_risk_pipeline(tmp_path):

    backtest_dir = tmp_path / "backtests"
    risk_dir = tmp_path / "risk"

    backtest_dir.mkdir()

    df = pd.DataFrame({
        "date": pd.bdate_range(
            "2025-01-01",
            periods=10,
            tz="UTC",
        ),

        "ticker": ["TEST"] * 10,

        "open": [
            100, 105, 110, 115, 112,
            108, 105, 110, 120, 125,
        ],

        "close": [
            102, 108, 112, 114, 110,
            106, 108, 115, 123, 127,
        ],

        "signal": [
            1, 1, 1, 0, 0,
            0, 1, 1, 0, 0,
        ],
    })

    results = run_backtest(
        df,
        initial_capital=10_000,
        transaction_cost=0.001,
        slippage=0.0005,
    )

    results["strategy"] = "SMA_20_50"

    orders = results.loc[
        results["trade"].isin(["BUY", "SELL"])
    ]

    results.to_parquet(
        backtest_dir / "backtest_results.parquet",
        index=False,
    )

    orders.to_parquet(
        backtest_dir / "trade_history.parquet",
        index=False,
    )

    risk, trades, completed, rolling = (
        run_risk_pipeline(
            backtest_dir=backtest_dir,
            output_dir=risk_dir,
            rolling_window=3,
        )
    )

    assert len(risk) == 1
    assert len(trades) == 1
    assert len(completed) == 2
    assert len(rolling) == 10

    assert trades.iloc[0]["open_positions"] == 0

    assert trades.iloc[0]["completed_trades"] == 2

    assert (
        risk.iloc[0]["cvar_95"]
        >= risk.iloc[0]["var_95"]
    )

    assert (
        risk_dir / "risk_metrics.parquet"
    ).exists()

    assert (
        risk_dir / "trade_metrics.parquet"
    ).exists()

    assert (
        risk_dir / "completed_trades.parquet"
    ).exists()

    assert (
        risk_dir / "rolling_risk_metrics.parquet"
    ).exists()
