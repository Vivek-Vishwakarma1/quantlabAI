
import pandas as pd
import pytest

from quantlab.backtesting.risk_engine import (
    run_risk_backtest,
    extract_risk_orders,
)

from quantlab.risk.risk_controls import RiskConfig

from quantlab.risk.trade_analytics import (
    reconstruct_completed_trades,
)


def sample_data():

    return pd.DataFrame({
        "ticker": ["TEST"] * 5,

        "date": pd.bdate_range(
            "2025-01-01", periods=5
        ),

        "open": [100, 100, 100, 90, 92],
        "high": [102, 103, 102, 94, 95],
        "low": [98, 98, 97, 88, 90],
        "close": [100, 102, 99, 92, 94],

        "signal": [1, 1, 1, 1, 1],

        "atr_14": [2.5] * 5,
    })


def test_next_day_entry():

    result = run_risk_backtest(
        sample_data(),
        transaction_cost=0,
        slippage=0,
    )

    assert result.loc[0, "position"] == 0
    assert result.loc[1, "trade"] == "BUY"


def test_gap_stop_execution():

    result = run_risk_backtest(
        sample_data(),
        transaction_cost=0,
        slippage=0,
    )

    assert result.loc[3, "trade"] == "SELL"

    assert result.loc[3, "exit_reason"] == (
        "STOP_GAP"
    )

    assert result.loc[3, "execution_price"] == 90


def test_gap_can_exceed_risk_budget():

    result = run_risk_backtest(
        sample_data(),
        transaction_cost=0,
        slippage=0,
    )

    # 20 shares bought at $100,
    # sold at $90 instead of the $95 stop.
    assert result["equity"].iloc[-1] == (
        pytest.approx(9800)
    )


def test_no_immediate_reentry():

    result = run_risk_backtest(
        sample_data(),
        transaction_cost=0,
        slippage=0,
    )

    assert (result["trade"] == "BUY").sum() == 1

    assert result.loc[4, "position"] == 0


def test_previous_atr_used():

    df = sample_data()

    df.loc[1, "atr_14"] = 10

    result = run_risk_backtest(
        df,
        transaction_cost=0,
        slippage=0,
    )

    # Entry-day ATR is not yet available
    # when the opening order executes.
    assert result.loc[1, "active_stop"] == (
        pytest.approx(95)
    )


def test_same_day_stop():

    df = sample_data()

    df.loc[1, "low"] = 94

    result = run_risk_backtest(
        df,
        transaction_cost=0,
        slippage=0,
    )

    assert bool(result.loc[1, "same_day_exit"])

    assert result.loc[1, "position"] == 0

    assert result.loc[1, "equity"] == (
        pytest.approx(9900)
    )

    result["strategy"] = "TEST"

    orders = extract_risk_orders(result)

    assert len(orders) == 2

    assert orders["trade"].tolist() == [
        "BUY", "SELL"
    ]

    completed = reconstruct_completed_trades(
        orders
    )

    assert len(completed) == 1

    assert completed.iloc[0]["net_pnl"] == (
        pytest.approx(-100)
    )


def test_trailing_stop_active_next_day():

    df = sample_data()

    df.loc[1, "high"] = 120
    df.loc[1, "low"] = 98
    df.loc[1, "close"] = 118

    config = RiskConfig(
        trailing_stop=True
    )

    result = run_risk_backtest(
        df,
        config=config,
        transaction_cost=0,
        slippage=0,
    )

    # Original stop applies on entry day.
    assert result.loc[1, "active_stop"] == 95

    # New stop calculated at close.
    assert result.loc[1, "stop_price"] == 115

    assert result.loc[1, "position"] == 1

    # Following day gaps below new stop.
    assert result.loc[2, "exit_reason"] == (
        "STOP_GAP"
    )


def test_equity_accounting():

    result = run_risk_backtest(sample_data())

    expected = (
        result["cash"]
        + result["shares"] * result["close"]
    )

    assert result["equity"].tolist() == (
        pytest.approx(expected.tolist())
    )

    assert (result["cash"] >= 0).all()
