
import pandas as pd
import pytest

from quantlab.backtesting.metrics import (
    calculate_performance_metrics,
)


def test_performance_metrics():

    df = pd.DataFrame({
        "equity": [10000, 15000, 12000],
        "strategy_return": [0.0, 0.5, -0.2],
        "drawdown": [0.0, 0.0, -0.2],
        "trade": ["HOLD", "BUY", "HOLD"],
        "transaction_fee": [0.0, 10.0, 0.0],
        "position": [0, 1, 1],
    })

    metrics = calculate_performance_metrics(df)

    assert metrics["final_equity"] == 12000

    assert metrics["total_return"] == pytest.approx(
        0.2
    )

    assert metrics["max_drawdown"] == pytest.approx(
        -0.2
    )

    assert metrics["buy_orders"] == 1
    assert metrics["total_fees"] == 10.0
