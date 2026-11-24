
import pandas as pd
import pytest

from quantlab.features.price_features import (
    calculate_price_features,
)


@pytest.fixture
def sample_market_data():
    dates = pd.bdate_range(
        start="2025-01-01",
        periods=220,
        tz="UTC"
    )

    # A deterministic rising price series
    prices = [100 + i for i in range(220)]
    return pd.DataFrame({
        "date": dates,
        "ticker": "TEST",
        "open": prices,
        "high": [p + 1 for p in prices],
        "low": [p - 1 for p in prices],
        "close": prices,
        "volume": [1000] * 220,
    })


def test_feature_columns_are_created(sample_market_data):
    result = calculate_price_features(sample_market_data)

    expected_columns = [
        "daily_return",
        "sma_20",
        "sma_50",
        "sma_200",
        "ema_12",
        "ema_26",
        "rsi_14",
        "macd",
        "macd_signal",
        "macd_histogram",
        "volatility_20",
        "momentum_20",
        "momentum_60",
    ]

    for column in expected_columns:
        assert column in result.columns


def test_daily_return_calculation(sample_market_data):
    result = calculate_price_features(sample_market_data)

    expected = 101 / 100 - 1

    assert result.loc[1, "daily_return"] == pytest.approx(
        expected
    )


def test_sma_20_calculation(sample_market_data):
    result = calculate_price_features(sample_market_data)

    # First 20 prices are 100 through 119
    expected = sum(range(100, 120)) / 20

    assert result.loc[19, "sma_20"] == pytest.approx(
        expected
    )


def test_rsi_is_between_zero_and_100(sample_market_data):
    result = calculate_price_features(sample_market_data)

    valid_rsi = result["rsi_14"].dropna()

    assert not valid_rsi.empty
    assert valid_rsi.between(0, 100).all()


def test_momentum_20_calculation(sample_market_data):
    result = calculate_price_features(sample_market_data)

    expected = 120 / 100 - 1

    assert result.loc[20, "momentum_20"] == pytest.approx(
        expected
    )


def test_features_are_calculated_separately_by_ticker(
    sample_market_data
):
    first = sample_market_data.copy()
    second = sample_market_data.copy()

    second["ticker"] = "TEST2"
    second["close"] = second["close"] * 2

    combined = pd.concat([first, second], ignore_index=True)
    result = calculate_price_features(combined)

    first_ticker = result[result["ticker"] == "TEST"]
    second_ticker = result[result["ticker"] == "TEST2"]

    assert first_ticker.iloc[19]["sma_20"] == pytest.approx(
        109.5
    )
    assert second_ticker.iloc[19]["sma_20"] == pytest.approx(
        219.0
    )


def test_future_prices_do_not_change_past_features(
    sample_market_data
):
    original = calculate_price_features(sample_market_data)

    extended_data = sample_market_data.copy()

    future_rows = extended_data.iloc[-10:].copy()
    future_rows["date"] = (
        future_rows["date"] + pd.Timedelta(days=365)
    )
    future_rows["close"] = future_rows["close"] * 10

    extended_data = pd.concat(
        [extended_data, future_rows],
        ignore_index=True
    )

    extended = calculate_price_features(extended_data)

    # Existing historical features must remain unchanged
    pd.testing.assert_series_equal(
        original["sma_20"],
        extended.iloc[:len(original)]["sma_20"],
        check_names=False
    )

    pd.testing.assert_series_equal(
        original["rsi_14"],
        extended.iloc[:len(original)]["rsi_14"],
        check_names=False
    )


def test_invalid_close_prices_are_rejected(sample_market_data):
    bad_data = sample_market_data.copy()
    bad_data.loc[10, "close"] = 0

    with pytest.raises(ValueError):
        calculate_price_features(bad_data)
