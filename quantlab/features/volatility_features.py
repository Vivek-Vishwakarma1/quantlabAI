
import numpy as np
import pandas as pd


def wilder_smoothing(
    values: pd.Series,
    window: int = 14,
) -> pd.Series:
    """Calculate Wilder's original smoothing."""

    if window < 1:
        raise ValueError("Window must be positive")

    values = pd.to_numeric(
        values, errors="raise"
    ).astype(float)

    if not np.isfinite(values).all():
        raise ValueError("Invalid input values")

    result = np.full(len(values), np.nan)

    if len(values) < window:
        return pd.Series(
            result, index=values.index
        )

    # Initial value: simple moving average
    result[window - 1] = (
        values.iloc[:window].mean()
    )

    # Subsequent values: Wilder smoothing
    for i in range(window, len(values)):

        result[i] = (
            result[i - 1] * (window - 1)
            + values.iloc[i]
        ) / window

    return pd.Series(
        result, index=values.index
    )


def calculate_atr(
    df: pd.DataFrame,
    window: int = 14,
) -> pd.DataFrame:

    if window < 1:
        raise ValueError("Window must be positive")

    required = {
        "ticker", "date", "high", "low", "close"
    }

    missing = required - set(df.columns)

    if missing:
        raise ValueError(
            f"Missing columns: {missing}"
        )

    result = df.copy()

    result["date"] = pd.to_datetime(
        result["date"], utc=True
    )

    if result[["ticker", "date"]].isna().any().any():
        raise ValueError("Missing ticker or date")

    result = result.sort_values(
        ["ticker", "date"]
    ).reset_index(drop=True)

    if result.duplicated(["ticker", "date"]).any():
        raise ValueError("Duplicate market records")

    for col in ["high", "low", "close"]:
        result[col] = pd.to_numeric(
            result[col], errors="raise"
        )

    prices = result[["high", "low", "close"]]

    if (
        not np.isfinite(prices.to_numpy()).all()
        or (prices <= 0).any().any()
    ):
        raise ValueError("Invalid prices")

    if (
        (result["high"] < result["low"])
        | (result["close"] > result["high"])
        | (result["close"] < result["low"])
    ).any():
        raise ValueError("Invalid OHLC relationship")

    previous_close = (
        result.groupby("ticker")["close"]
        .shift(1)
    )

    true_ranges = pd.concat([
        result["high"] - result["low"],
        (result["high"] - previous_close).abs(),
        (result["low"] - previous_close).abs(),
    ], axis=1)

    result["true_range"] = true_ranges.max(
        axis=1
    )

    result[f"atr_{window}"] = (
        result.groupby("ticker")["true_range"]
        .transform(
            lambda x: wilder_smoothing(x, window)
        )
    )

    result[f"atr_pct_{window}"] = (
        result[f"atr_{window}"]
        / result["close"]
    )

    return result
