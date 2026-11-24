
import pandas as pd
import pytest

from quantlab.backtesting.engine import run_backtest


@pytest.fixture
def sample_data():

    return pd.DataFrame({
        "date": pd.bdate_range(
            "2025-01-06", periods=4
        ),
        "ticker": ["TEST"] * 4,
        "open": [98, 105, 112, 114],
        "close": [100, 110, 115, 113],
        "signal": [1, 1, 0, 0],
    })


def test_no_look_ahead_bias(sample_data):

    result = run_backtest(
        sample_data,
        transaction_cost=0,
        slippage=0,
    )

    assert result.loc[0, "position"] == 0
    assert result.loc[1, "trade"] == "BUY"
    assert result.loc[1, "execution_price"] == 105

    assert result.loc[3, "trade"] == "SELL"
    assert result.loc[3, "execution_price"] == 114


def test_final_equity_without_costs(sample_data):

    result = run_backtest(
        sample_data,
        initial_capital=10_000,
        transaction_cost=0,
        slippage=0,
    )

    expected = 10_000 / 105 * 114

    assert result["equity"].iloc[-1] == pytest.approx(
        expected
    )


def test_transaction_costs_reduce_equity(sample_data):

    no_costs = run_backtest(
        sample_data,
        transaction_cost=0,
        slippage=0,
    )

    with_costs = run_backtest(
        sample_data,
        transaction_cost=0.001,
        slippage=0.0005,
    )

    assert (
        with_costs["equity"].iloc[-1]
        < no_costs["equity"].iloc[-1]
    )

    assert with_costs["transaction_fee"].sum() > 0


def test_cash_is_never_negative(sample_data):

    result = run_backtest(sample_data)

    assert (result["cash"] >= 0).all()


def test_multiple_tickers_are_rejected(sample_data):

    second = sample_data.copy()
    second["ticker"] = "TEST2"

    combined = pd.concat(
        [sample_data, second],
        ignore_index=True
    )

    with pytest.raises(ValueError):
        run_backtest(combined)


def test_no_signal_preserves_capital(sample_data):

    sample_data["signal"] = 0

    result = run_backtest(sample_data)

    assert (result["equity"] == 10_000).all()
    assert (result["position"] == 0).all()
    assert result["transaction_fee"].sum() == 0
