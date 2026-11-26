
import numpy as np
import pandas as pd
import pytest

from quantlab.risk.risk_metrics import (
    historical_var,
    historical_cvar,
    downside_volatility,
    sortino_ratio,
    calculate_drawdown_duration,
    rolling_sharpe_ratio,
)


def test_historical_var():

    returns = pd.Series([
        -0.10, -0.05, 0.0, 0.05, 0.10
    ])

    result = historical_var(
        returns, confidence=0.80
    )

    assert result == pytest.approx(0.06)


def test_historical_cvar():

    returns = pd.Series([
        -0.10, -0.05, 0.0, 0.05, 0.10
    ])

    result = historical_cvar(
        returns, confidence=0.80
    )

    assert result == pytest.approx(0.10)


def test_cvar_at_least_var():

    returns = pd.Series([
        -0.15, -0.08, -0.03, 0.01, 0.04
    ])

    assert (
        historical_cvar(returns)
        >= historical_var(returns)
    )


def test_invalid_confidence():

    with pytest.raises(ValueError):
        historical_var(
            [0.01, -0.02],
            confidence=1.5,
        )


def test_downside_volatility():

    returns = pd.Series([
        0.02, -0.01, 0.03, -0.02
    ])

    expected = (
        np.sqrt(
            (0.01 ** 2 + 0.02 ** 2) / 4
        ) * np.sqrt(252)
    )

    assert downside_volatility(
        returns
    ) == pytest.approx(expected)


def test_sortino_ratio():

    returns = pd.Series([
        0.02, -0.01, 0.03, -0.02
    ])

    expected = (
        returns.mean() * 252
        / downside_volatility(returns)
    )

    assert sortino_ratio(
        returns
    ) == pytest.approx(expected)


def test_sortino_without_downside():

    returns = pd.Series([
        0.01, 0.02, 0.03
    ])

    assert np.isnan(sortino_ratio(returns))


def test_drawdown_duration():

    drawdown = pd.Series([
        0.0,
        -0.05,
        -0.10,
        -0.03,
        0.0,
        -0.02,
        -0.04,
        0.0,
    ])

    duration = calculate_drawdown_duration(
        drawdown
    )

    assert duration.tolist() == [
        0, 1, 2, 3, 0, 1, 2, 0
    ]

    assert duration.max() == 3


def test_rolling_sharpe():

    returns = pd.Series([
        0.01, -0.02, 0.03, 0.01, 0.02
    ])

    result = rolling_sharpe_ratio(
        returns, window=3
    )

    assert result.iloc[:2].isna().all()

    assert result.iloc[2:].notna().all()


def test_rolling_sharpe_no_future_leakage():

    returns = pd.Series([
        0.01, -0.02, 0.03, 0.01, 0.02
    ])

    original = rolling_sharpe_ratio(
        returns, window=3
    )

    modified = returns.copy()
    modified.iloc[-1] = -0.50

    changed = rolling_sharpe_ratio(
        modified, window=3
    )

    pd.testing.assert_series_equal(
        original.iloc[:-1],
        changed.iloc[:-1],
    )
