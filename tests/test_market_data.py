
import pandas as pd

from quantlab.data.market_data import normalize_history


def test_normalize_history():

    history = pd.DataFrame({
        "Open": [100, 105],
        "High": [110, 115],
        "Low": [95, 100],
        "Close": [108, 112],
        "Volume": [1000000, 1200000],
    }, index=pd.to_datetime([
        "2026-01-05",
        "2026-01-06"
    ]))

    result = normalize_history(history, "NVDA")

    assert len(result) == 2
    assert "ticker" in result.columns
    assert "date" in result.columns

    assert result["ticker"].unique().tolist() == ["NVDA"]

    assert result["close"].iloc[0] == 108


def test_empty_history():

    result = normalize_history(
        pd.DataFrame(),
        "NVDA"
    )

    assert result.empty
    assert "ticker" in result.columns
