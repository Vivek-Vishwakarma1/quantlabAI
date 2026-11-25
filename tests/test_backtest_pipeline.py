
import pandas as pd

from quantlab.features.price_features import (
    calculate_price_features,
)

from quantlab.backtesting.backtest_pipeline import (
    run_backtest_pipeline,
)

from quantlab.backtesting.metrics import (
    compare_with_benchmark,
)


def test_backtest_pipeline(tmp_path):

    dates = pd.bdate_range(
        "2025-01-01",
        periods=220,
        tz="UTC",
    )

    prices = [100 + i for i in range(220)]

    df = pd.DataFrame({
        "date": dates,
        "ticker": ["TEST"] * 220,
        "open": prices,
        "high": [p + 1 for p in prices],
        "low": [p - 1 for p in prices],
        "close": prices,
        "volume": [1000] * 220,
    })

    features = calculate_price_features(df)

    input_path = tmp_path / "features.parquet"
    output_dir = tmp_path / "backtests"

    features.to_parquet(
        input_path,
        index=False,
    )

    results, metrics, trades = run_backtest_pipeline(
        input_path=input_path,
        output_dir=output_dir,
    )

    assert len(metrics) == 2

    assert set(metrics["strategy"]) == {
        "SMA_20_50",
        "BUY_AND_HOLD",
    }

    assert not results.empty
    assert not trades.empty

    assert (
        output_dir / "backtest_results.parquet"
    ).exists()

    assert (
        output_dir / "backtest_metrics.parquet"
    ).exists()

    assert (
        output_dir / "trade_history.parquet"
    ).exists()

    # Both strategies must have the same dates
    strategy_dates = results.loc[
        results["strategy"] == "SMA_20_50",
        "date"
    ].reset_index(drop=True)

    benchmark_dates = results.loc[
        results["strategy"] == "BUY_AND_HOLD",
        "date"
    ].reset_index(drop=True)

    pd.testing.assert_series_equal(
        strategy_dates,
        benchmark_dates,
    )

    # Validate comparison output
    comparison = compare_with_benchmark(metrics)

    assert len(comparison) == 1
    assert "excess_return" in comparison.columns
    assert "sharpe_improvement" in comparison.columns
