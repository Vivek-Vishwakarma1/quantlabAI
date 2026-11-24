
import numpy as np
import pandas as pd


def run_backtest(
    df: pd.DataFrame,
    initial_capital: float = 10_000,
    transaction_cost: float = 0.001,
    slippage: float = 0.0005,
) -> pd.DataFrame:
    """
    Run a single-ticker, long-only backtest.

    Signals are generated at the close.
    Trades execute at the next session's open.

    Assumptions:
    - Fractional shares allowed
    - No leverage or short selling
    - No interest on cash
    - Costs expressed as decimal rates
    """

    required = {
        "date", "ticker", "open",
        "close", "signal"
    }

    missing = required - set(df.columns)

    if missing:
        raise ValueError(
            f"Missing columns: {sorted(missing)}"
        )

    if df.empty:
        raise ValueError("Input data is empty")

    if df["ticker"].nunique(dropna=False) != 1:
        raise ValueError(
            "Backtest supports one ticker at a time"
        )

    if not np.isfinite(initial_capital) or initial_capital <= 0:
        raise ValueError("Initial capital must be positive")

    if not 0 <= transaction_cost < 1:
        raise ValueError("Invalid transaction cost")

    if not 0 <= slippage < 1:
        raise ValueError("Invalid slippage")

    result = df.copy()

    result["date"] = pd.to_datetime(
        result["date"], utc=True
    )

    result = result.sort_values(
        "date"
    ).reset_index(drop=True)

    if result["date"].isna().any():
        raise ValueError("Missing dates")

    if result["date"].duplicated().any():
        raise ValueError("Duplicate trading dates")

    prices = result[["open", "close"]].to_numpy(
        dtype=float
    )

    if not np.isfinite(prices).all() or (prices <= 0).any():
        raise ValueError("Invalid prices")

    if not result["signal"].isin([0, 1]).all():
        raise ValueError("Signals must be 0 or 1")

    # Yesterday's signal becomes today's target
    result["target_position"] = (
        result["signal"]
        .shift(1)
        .fillna(0)
        .astype(int)
    )

    cash = float(initial_capital)
    shares = 0.0
    records = []

    for row in result.itertuples(index=False):

        trade = "HOLD"
        fee = 0.0
        execution_price = np.nan
        traded_shares = 0.0

        # Enter a long position
        if row.target_position == 1 and shares == 0:

            execution_price = row.open * (
                1 + slippage
            )

            # Reserve enough cash to pay the fee
            shares = cash / (
                execution_price
                * (1 + transaction_cost)
            )

            trade_value = shares * execution_price
            fee = trade_value * transaction_cost

            cash -= trade_value + fee
            cash = max(cash, 0.0)

            traded_shares = shares
            trade = "BUY"

        # Exit the long position
        elif row.target_position == 0 and shares > 0:

            execution_price = row.open * (
                1 - slippage
            )

            trade_value = shares * execution_price
            fee = trade_value * transaction_cost

            cash += trade_value - fee

            traded_shares = -shares
            shares = 0.0
            trade = "SELL"

        # Mark portfolio to market at today's close
        market_value = shares * row.close
        equity = cash + market_value

        records.append({
            "cash": cash,
            "shares": shares,
            "position": int(shares > 0),
            "trade": trade,
            "traded_shares": traded_shares,
            "execution_price": execution_price,
            "transaction_fee": fee,
            "market_value": market_value,
            "equity": equity,
        })

    simulation = pd.DataFrame(records)

    result = pd.concat(
        [result, simulation],
        axis=1
    )

    # Daily portfolio returns
    previous_equity = (
        result["equity"]
        .shift(1)
        .fillna(initial_capital)
    )

    result["strategy_return"] = (
        result["equity"] / previous_equity - 1
    )

    result["cumulative_return"] = (
        result["equity"] / initial_capital - 1
    )

    # Track historical peak, including initial capital
    result["peak_equity"] = (
        result["equity"]
        .cummax()
        .clip(lower=initial_capital)
    )

    result["drawdown"] = (
        result["equity"]
        / result["peak_equity"] - 1
    )

    return result
