
import pandas as pd

from quantlab.strategies.sma_crossover import (
    generate_sma_signals,
)


def test_sma_crossover_signals():

    df = pd.DataFrame({
        "date": pd.date_range("2025-01-01", periods=5),
        "ticker": ["TEST"] * 5,
        "close": [100, 101, 103, 99, 98],
        "sma_20": [98, 101, 103, 99, 98],
        "sma_50": [100, 100, 101, 102, 102],
    })

    result = generate_sma_signals(df)

    assert result["signal"].tolist() == [
        0, 1, 1, 0, 0
    ]

    assert result["signal_change"].tolist() == [
        0, 1, 0, -1, 0
    ]


def test_missing_indicators_do_not_generate_buy():

    df = pd.DataFrame({
        "date": pd.date_range("2025-01-01", periods=2),
        "ticker": ["TEST"] * 2,
        "close": [100, 101],
        "sma_20": [None, 101],
        "sma_50": [None, None],
    })

    result = generate_sma_signals(df)

    assert result["signal"].tolist() == [0, 0]
