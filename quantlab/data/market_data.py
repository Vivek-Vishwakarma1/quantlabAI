
from pathlib import Path
from datetime import datetime, timezone

import pandas as pd
import yfinance as yf

from quantlab.config import get_settings
from quantlab.data.validation import validate_market_data


# Initial research universe
DEFAULT_TICKERS = [
    "NVDA",
    "MSFT",
    "AAPL",
    "AMZN",
    "GOOGL",
]

REQUIRED_COLUMNS = [
    "date",
    "ticker",
    "open",
    "high",
    "low",
    "close",
    "volume",
]




def normalize_history(history, ticker):
    """
    Normalize Yahoo Finance historical data into a
    consistent market-data DataFrame.
    """

    import pandas as pd

    required_columns = [
        "date", "ticker", "open", "high",
        "low", "close", "volume"
    ]

    if history is None or history.empty:
        return pd.DataFrame(columns=required_columns)

    df = history.copy()

    # Yahoo Finance may return dates as:
    # 1. A DatetimeIndex
    # 2. A regular Date column
    # 3. A Datetime column
    if isinstance(df.index, pd.DatetimeIndex):
        df = df.reset_index()

    # Normalize column names
    df.columns = [
        str(col).strip().lower()
        for col in df.columns
    ]

    # Find the date column
    date_column = next(
        (
            col for col in ["date", "datetime", "index"]
            if col in df.columns
        ),
        None
    )

    if date_column is None:
        raise ValueError(
            f"No date column found for {ticker}. "
            f"Available columns: {df.columns.tolist()}"
        )

    # Standardize date column
    df = df.rename(columns={date_column: "date"})

    # Required market columns
    market_columns = [
        "open", "high", "low", "close", "volume"
    ]

    missing = [
        col for col in market_columns
        if col not in df.columns
    ]

    if missing:
        raise ValueError(
            f"Missing columns for {ticker}: {missing}. "
            f"Available columns: {df.columns.tolist()}"
        )

    # Add ticker
    df["ticker"] = ticker

    # Convert data types
    df["date"] = pd.to_datetime(
        df["date"], utc=True, errors="coerce"
    )

    for col in market_columns:
        df[col] = pd.to_numeric(
            df[col], errors="coerce"
        )

    # Keep only required columns
    df = df[required_columns]

    # Remove invalid dates
    df = df.dropna(subset=["date"])

    # Sort chronologically
    df = df.sort_values("date").reset_index(drop=True)

    return df

def download_market_data(
    tickers: list[str] = DEFAULT_TICKERS,
    period: str = "10y",
    interval: str = "1d",
) -> pd.DataFrame:
    """
    Download historical market data for multiple tickers.
    """

    all_data = []

    for ticker in tickers:

        print(f"Downloading {ticker}...")

        history = yf.Ticker(ticker).history(
            period=period,
            interval=interval,
            auto_adjust=True,
            actions=False,
        )

        if history.empty:
            print(f"WARNING: No data returned for {ticker}")
            continue

        normalized = normalize_history(history, ticker)

        all_data.append(normalized)

        print(f"Downloaded {len(normalized)} rows for {ticker}")

    if not all_data:
        raise RuntimeError("No market data was downloaded.")

    result = pd.concat(all_data, ignore_index=True)

    result = result.sort_values(
        ["ticker", "date"]
    ).reset_index(drop=True)

    # Add ingestion metadata
    result["data_source"] = "yfinance"
    result["price_adjustment"] = "auto_adjusted"
    result["downloaded_at"] = datetime.now(
        timezone.utc
    ).isoformat()

    return result


def save_market_data(
    df: pd.DataFrame,
    output_path: Path | None = None,
) -> Path:
    """
    Validate and save market data to Parquet.
    """

    report = validate_market_data(df)

    if not report["is_valid"]:
        raise ValueError(
            f"Market data validation failed: {report}"
        )

    settings = get_settings()

    if output_path is None:
        output_path = (
            settings.data_dir
            / "raw"
            / "us_equities_daily.parquet"
        )

    output_path.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    df.to_parquet(output_path, index=False)

    print(f"Saved market data: {output_path}")

    return output_path


def run_ingestion():
    """
    Execute the complete ingestion workflow.
    """

    data = download_market_data()

    save_market_data(data)

    print("\nINGESTION SUMMARY")
    print("-----------------")
    print(f"Total records: {len(data):,}")
    print(f"Companies: {data['ticker'].nunique()}")
    print(f"Date range: {data['date'].min()} to {data['date'].max()}")


if __name__ == "__main__":
    run_ingestion()
