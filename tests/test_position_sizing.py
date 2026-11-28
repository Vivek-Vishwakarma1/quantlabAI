
import pytest

from quantlab.risk.position_sizing import (
    calculate_position_size,
)


def test_basic_position_size():

    result = calculate_position_size(
        equity=10_000,
        available_cash=10_000,
        entry_price=150,
        stop_price=140,
        risk_fraction=0.01,
        transaction_cost=0,
        slippage=0,
    )

    assert result.quantity == pytest.approx(10)
    assert result.planned_risk == pytest.approx(100)

    assert result.capital_required == (
        pytest.approx(1500)
    )


def test_cash_constraint():

    result = calculate_position_size(
        equity=10_000,
        available_cash=500,
        entry_price=100,
        stop_price=99,
        transaction_cost=0,
        slippage=0,
    )

    assert result.quantity == pytest.approx(5)


def test_allocation_constraint():

    result = calculate_position_size(
        equity=10_000,
        available_cash=10_000,
        entry_price=100,
        stop_price=99,
        max_allocation=0.20,
        transaction_cost=0,
        slippage=0,
    )

    assert result.quantity == pytest.approx(20)


def test_costs_reduce_position_size():

    result = calculate_position_size(
        equity=10_000,
        available_cash=10_000,
        entry_price=100,
        stop_price=95,
        transaction_cost=0.001,
        slippage=0.0005,
    )

    assert result.quantity < 20

    assert result.planned_risk <= (
        result.risk_budget + 1e-8
    )


def test_whole_shares():

    result = calculate_position_size(
        equity=10_000,
        available_cash=10_000,
        entry_price=100,
        stop_price=93,
        transaction_cost=0,
        slippage=0,
        fractional_shares=False,
    )

    assert result.quantity == 14


def test_invalid_stop():

    with pytest.raises(ValueError):

        calculate_position_size(
            equity=10_000,
            available_cash=10_000,
            entry_price=100,
            stop_price=105,
        )
