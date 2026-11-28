
import pytest

from quantlab.risk.risk_controls import (
    RiskConfig,
    calculate_initial_stop,
    check_stop_execution,
    update_trailing_stop,
)


def test_fixed_stop():

    config = RiskConfig(
        stop_mode="fixed",
        fixed_stop_pct=0.05,
    )

    stop = calculate_initial_stop(
        entry_price=100,
        atr=4,
        config=config,
    )

    assert stop == pytest.approx(95)


def test_atr_stop():

    config = RiskConfig(
        stop_mode="atr",
        atr_multiplier=2,
    )

    stop = calculate_initial_stop(
        entry_price=100,
        atr=4,
        config=config,
    )

    assert stop == pytest.approx(92)


def test_intraday_stop():

    assert check_stop_execution(
        open_price=98,
        low_price=93,
        stop_price=95,
    ) == 95


def test_gap_stop():

    assert check_stop_execution(
        open_price=88,
        low_price=85,
        stop_price=95,
    ) == 88


def test_stop_not_triggered():

    assert check_stop_execution(
        open_price=100,
        low_price=97,
        stop_price=95,
    ) is None


def test_trailing_stop_increases():

    config = RiskConfig(
        atr_multiplier=2,
        trailing_stop=True,
    )

    stop = update_trailing_stop(
        current_stop=90,
        highest_price=120,
        atr=5,
        config=config,
    )

    assert stop == 110


def test_trailing_stop_never_decreases():

    config = RiskConfig(
        atr_multiplier=2,
        trailing_stop=True,
    )

    stop = update_trailing_stop(
        current_stop=110,
        highest_price=120,
        atr=10,
        config=config,
    )

    assert stop == 110
