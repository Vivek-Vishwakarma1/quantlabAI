
import pandas as pd


REQUIRED_MARKET_COLUMNS = [
    "date",
    "ticker",
    "open",
    "high",
    "low",
    "close",
    "volume",
]


def validate_market_data(df: pd.DataFrame) -> dict:
    """
    Validate financial market data.
    """

    report = {
        "is_valid": True,
        "total_rows": len(df),
        "missing_columns": [],
        "missing_values": {},
        "duplicate_records": 0,
        "invalid_ohlc_records": 0,
        "negative_volume_records": 0,
    }

    # Check required columns
    missing_columns = [
        col for col in REQUIRED_MARKET_COLUMNS
        if col not in df.columns
    ]

    report["missing_columns"] = missing_columns

    if missing_columns:
        report["is_valid"] = False
        return report

    # Check null values
    required_data = df[REQUIRED_MARKET_COLUMNS]

    missing_values = required_data.isnull().sum()

    report["missing_values"] = {
        key: int(value)
        for key, value in missing_values.items()
    }

    if missing_values.sum() > 0:
        report["is_valid"] = False

    # Check duplicate ticker/date combinations
    duplicates = df.duplicated(
        subset=["ticker", "date"]
    ).sum()

    report["duplicate_records"] = int(duplicates)

    if duplicates > 0:
        report["is_valid"] = False

    # Validate OHLC price relationships
    invalid_ohlc = (
        (df["high"] < df["low"]) |
        (df["high"] < df["open"]) |
        (df["high"] < df["close"]) |
        (df["low"] > df["open"]) |
        (df["low"] > df["close"]) |
        (df[["open", "high", "low", "close"]] <= 0).any(axis=1)
    )

    report["invalid_ohlc_records"] = int(
        invalid_ohlc.sum()
    )

    if invalid_ohlc.any():
        report["is_valid"] = False

    # Volume cannot be negative
    negative_volume = df["volume"] < 0

    report["negative_volume_records"] = int(
        negative_volume.sum()
    )

    if negative_volume.any():
        report["is_valid"] = False

    return report
