import pandas as pd


def calculate_price_features(
    df: pd.DataFrame,
) -> pd.DataFrame:
    """
    Calculate price, trend, momentum and volatility
    features independently for each ticker.

    Input must contain:
    date, ticker, close
    """

    required_columns = {"date", "ticker", "close"}
    missing = required_columns - set(df.columns)

    if missing:
        raise ValueError(
            f"Missing required columns: {sorted(missing)}"
        )

    if df.empty:
        return df.copy()

    result = df.copy()
    result["date"] = pd.to_datetime(
        result["date"], utc=True
    )

    result["close"] = pd.to_numeric(
        result["close"], errors="coerce"
    )

    if result["close"].isna().any():
        raise ValueError("Close contains missing or invalid values")

    if (result["close"] <= 0).any():
        raise ValueError("Close prices must be positive")

    result = result.sort_values(
        ["ticker", "date"]
    ).reset_index(drop=True)

    if result.duplicated(["ticker", "date"]).any():
        raise ValueError("Duplicate ticker/date records found")

    def calculate_for_ticker(group):
        group = group.copy()

        close = group["close"]

        # 1. Daily percentage return
        group["daily_return"] = close.pct_change(
            fill_method=None
        )

        # 2. Simple moving averages
        group["sma_20"] = close.rolling(20).mean()
        group["sma_50"] = close.rolling(50).mean()
        group["sma_200"] = close.rolling(200).mean()

        # 3. Exponential moving averages
        group["ema_12"] = close.ewm(
            span=12, adjust=False, min_periods=12
        ).mean()

        group["ema_26"] = close.ewm(
            span=26, adjust=False, min_periods=26
        ).mean()

        # 4. RSI (14-period Wilder-style smoothing)
        price_change = close.diff()

        gains = price_change.clip(lower=0)
        losses = -price_change.clip(upper=0)

        avg_gain = gains.ewm(
            alpha=1 / 14,
            adjust=False,
            min_periods=14
        ).mean()

        avg_loss = losses.ewm(
            alpha=1 / 14,
            adjust=False,
            min_periods=14
        ).mean()

        relative_strength = avg_gain / avg_loss
        rsi = 100 - (100 / (1 + relative_strength))

        # Handle edge cases
        rsi = rsi.mask(
            (avg_loss == 0) & (avg_gain > 0), 100
        )
        rsi = rsi.mask(
            (avg_loss == 0) & (avg_gain == 0), 50
        )

        group["rsi_14"] = rsi

        # 5. MACD
        group["macd"] = group["ema_12"] - group["ema_26"]

        group["macd_signal"] = group["macd"].ewm(
            span=9, adjust=False, min_periods=9
        ).mean()

        group["macd_histogram"] = (
            group["macd"] - group["macd_signal"]
        )

        # 6. Rolling volatility (annualized)
        group["volatility_20"] = (
            group["daily_return"]
            .rolling(20)
            .std()
            * (252 ** 0.5)
        )

        # 7. Price momentum
        group["momentum_20"] = close.pct_change(
            periods=20, fill_method=None
        )

        group["momentum_60"] = close.pct_change(
            periods=60, fill_method=None
        )

        return group

    features = result.groupby("ticker", group_keys=False).apply(
    calculate_for_ticker
    )
    features["ticker"] = result["ticker"]
    return features.reset_index(drop=True)
