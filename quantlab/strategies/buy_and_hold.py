
import pandas as pd


def generate_buy_and_hold_signals(
    df: pd.DataFrame,
) -> pd.DataFrame:
    """
    Generate signals for a buy-and-hold benchmark.

    Buy at the next session's open and
    remain invested until the backtest ends.
    """

    required = {"date", "ticker", "open", "close"}

    missing = required - set(df.columns)

    if missing:
        raise ValueError(
            f"Missing columns: {sorted(missing)}"
        )

    result = df.copy()

    result = result.sort_values(
        ["ticker", "date"]
    ).reset_index(drop=True)

    result["signal_ready"] = True
    result["signal"] = 1

    previous_signal = (
        result.groupby("ticker")["signal"]
        .shift(1)
        .fillna(0)
    )

    result["signal_change"] = (
        result["signal"] - previous_signal
    ).astype(int)

    return result
