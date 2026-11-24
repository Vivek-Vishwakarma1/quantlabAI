
import pandas as pd


def generate_sma_signals(
    df: pd.DataFrame,
    fast_window: int = 20,
    slow_window: int = 50,
) -> pd.DataFrame:
    """
    Generate long-only moving average target positions.

    signal = 1: Invested
    signal = 0: Cash

    Signals are generated using information
    available at the end of each trading session.
    """

    if not 0 < fast_window < slow_window:
        raise ValueError(
            "Windows must satisfy 0 < fast < slow"
        )

    fast_col = f"sma_{fast_window}"
    slow_col = f"sma_{slow_window}"

    required = {
        "date", "ticker", "close",
        fast_col, slow_col
    }

    missing = required - set(df.columns)

    if missing:
        raise ValueError(
            f"Missing columns: {sorted(missing)}"
        )

    result = df.copy()

    result = result.sort_values(
        ["ticker", "date"]
    ).reset_index(drop=True)

    # Convert moving average columns to numeric types
    result[fast_col] = pd.to_numeric(
        result[fast_col], errors="coerce"
    )

    result[slow_col] = pd.to_numeric(
        result[slow_col], errors="coerce"
    )

    # Indicators must be available
    result["signal_ready"] = (
        result[fast_col].notna()
        & result[slow_col].notna()
    )

    # Target position
    result["signal"] = (
        result["signal_ready"]
        & (result[fast_col] > result[slow_col])
    ).astype(int)

    # Identify changes in target position
    previous_signal = (
        result.groupby("ticker")["signal"]
        .shift(1)
        .fillna(0)
    )

    result["signal_change"] = (
        result["signal"] - previous_signal
    ).astype(int)

    return result
