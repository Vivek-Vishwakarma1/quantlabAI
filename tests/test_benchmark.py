
import pandas as pd
import pytest

from quantlab.strategies.buy_and_hold import (
    generate_buy_and_hold_signals,
)

from quantlab.backtesting.engine import run_backtest


def test_buy_and_hold_signals():

    df = pd.DataFrame({
        "date": pd.bdate_range(
            "2025-01-01", periods=4
        ),
        "ticker": ["TEST"] * 4,
        "open": [100, 110, 120, 130],
        "close": [105, 115, 125, 135],
    })

    result = generate_buy_and_hold_signals(df)

    assert result["signal"].tolist() == [
        1, 1, 1, 1
    ]

    assert result["signal_change"].tolist() == [
        1, 0, 0, 0
    ]


def test_buy_and_hold_execution():

    df = pd.DataFrame({
        "date": pd.bdate_range(
            "2025-01-01", periods=4
        ),
        "ticker": ["TEST"] * 4,
        "open": [100, 110, 120, 130],
        "close": [105, 115, 125, 135],
    })

    signals = generate_buy_and_hold_signals(df)

    result = run_backtest(
        signals,
        initial_capital=10_000,
        transaction_cost=0,
        slippage=0,
    )

    assert result.loc[0, "position"] == 0
    assert result.loc[1, "trade"] == "BUY"

    assert (result["trade"] == "BUY").sum() == 1
    assert (result["trade"] == "SELL").sum() == 0

    expected_equity = 10_000 / 110 * 135

    assert result["equity"].iloc[-1] == pytest.approx(
        expected_equity
    )
