
import pandas as pd

from quantlab.data.validation import validate_market_data


def sample_data():
    return pd.DataFrame({
        "date": pd.to_datetime([
            "2026-01-05",
            "2026-01-06"
        ], utc=True),
        "ticker": ["NVDA", "NVDA"],
        "open": [100, 105],
        "high": [110, 115],
        "low": [95, 100],
        "close": [108, 112],
        "volume": [1000000, 1200000],
    })


def test_valid_market_data():
    report = validate_market_data(sample_data())

    assert report["is_valid"] is True


def test_duplicate_records():
    df = sample_data()
    df = pd.concat([df, df.iloc[[0]]], ignore_index=True)

    report = validate_market_data(df)

    assert report["is_valid"] is False
    assert report["duplicate_records"] == 1


def test_invalid_ohlc():
    df = sample_data()
    df.loc[0, "high"] = 90

    report = validate_market_data(df)

    assert report["is_valid"] is False
    assert report["invalid_ohlc_records"] == 1


def test_negative_volume():
    df = sample_data()
    df.loc[0, "volume"] = -100

    report = validate_market_data(df)

    assert report["is_valid"] is False
    assert report["negative_volume_records"] == 1
