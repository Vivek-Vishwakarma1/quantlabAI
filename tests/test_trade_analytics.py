
import numpy as np
import pandas as pd
import pytest

from quantlab.risk.trade_analytics import (
    reconstruct_completed_trades,
    calculate_trade_metrics,
)


def sample_orders():

    return pd.DataFrame({
        "ticker": ["TEST"] * 4,
        "strategy": ["SMA_20_50"] * 4,

        "date": pd.to_datetime([
            "2025-01-01",
            "2025-01-11",
            "2025-02-01",
            "2025-02-11",
        ], utc=True),

        "trade": [
            "BUY", "SELL", "BUY", "SELL"
        ],

        "traded_shares": [
            100, -100, 100, -100
        ],

        "execution_price": [
            100, 120, 100, 90
        ],

        "transaction_fee": [
            10, 12, 10, 9
        ],
    })


def test_reconstruct_completed_trades():

    trades = reconstruct_completed_trades(
        sample_orders()
    )

    assert len(trades) == 2

    assert trades.iloc[0]["net_pnl"] == (
        pytest.approx(1978)
    )

    assert trades.iloc[1]["net_pnl"] == (
        pytest.approx(-1019)
    )

    assert trades.iloc[0]["holding_days"] == 10

    assert trades.iloc[0]["trade_return"] == (
        pytest.approx(1978 / 10010)
    )


def test_trade_metrics():

    trades = reconstruct_completed_trades(
        sample_orders()
    )

    metrics = calculate_trade_metrics(trades)

    assert metrics["completed_trades"] == 2
    assert metrics["winning_trades"] == 1
    assert metrics["losing_trades"] == 1

    assert metrics["win_rate"] == 0.5

    assert metrics["profit_factor"] == (
        pytest.approx(1978 / 1019)
    )

    assert metrics["total_realized_pnl"] == (
        pytest.approx(959)
    )

    assert metrics["expectancy_usd"] == (
        pytest.approx(479.5)
    )


def test_open_trade_excluded():

    orders = sample_orders().iloc[:3]

    trades = reconstruct_completed_trades(
        orders
    )

    assert len(trades) == 1


def test_no_completed_trades():

    orders = sample_orders().iloc[:1]

    trades = reconstruct_completed_trades(
        orders
    )

    metrics = calculate_trade_metrics(trades)

    assert metrics["completed_trades"] == 0
    assert np.isnan(metrics["win_rate"])
    assert np.isnan(metrics["profit_factor"])


def test_sell_without_buy():

    orders = sample_orders().iloc[1:2]

    with pytest.raises(ValueError):
        reconstruct_completed_trades(orders)


def test_partial_exit_rejected():

    orders = sample_orders().iloc[:2].copy()

    orders.loc[1, "traded_shares"] = -50

    with pytest.raises(ValueError):
        reconstruct_completed_trades(orders)


def test_multiple_tickers():

    orders = sample_orders()

    second_ticker = orders.copy()
    second_ticker["ticker"] = "TEST2"

    combined = pd.concat(
        [orders, second_ticker],
        ignore_index=True,
    )

    trades = reconstruct_completed_trades(
        combined
    )

    assert len(trades) == 4

    assert set(trades["ticker"]) == {
        "TEST", "TEST2"
    }


def test_same_day_entry_and_exit():

    orders = pd.DataFrame({
        "ticker": ["TEST", "TEST"],
        "strategy": ["SMA_ATR_STOP"] * 2,
        "date": ["2025-01-01"] * 2,
        "order_sequence": [1, 2],
        "trade": ["BUY", "SELL"],
        "traded_shares": [20, -20],
        "execution_price": [100, 95],
        "transaction_fee": [0, 0],
    })

    # Reverse input to verify execution sorting
    orders = orders.iloc[::-1]

    completed = reconstruct_completed_trades(
        orders
    )

    assert len(completed) == 1

    assert completed.iloc[0]["net_pnl"] == (
        pytest.approx(-100)
    )

    assert completed.iloc[0]["trade_return"] == (
        pytest.approx(-0.05)
    )

    assert completed.iloc[0]["holding_days"] == 0
