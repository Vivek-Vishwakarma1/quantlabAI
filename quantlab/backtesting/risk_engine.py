
import math

import numpy as np
import pandas as pd

from quantlab.risk.position_sizing import (
    calculate_position_size,
)

from quantlab.risk.risk_controls import (
    RiskConfig,
    calculate_initial_stop,
    check_stop_execution,
    update_trailing_stop,
)


def run_risk_backtest(
    df: pd.DataFrame,
    config: RiskConfig = RiskConfig(),
    initial_capital: float = 10_000,
    transaction_cost: float = 0.001,
    slippage: float = 0.0005,
    atr_column: str = "atr_14",
) -> pd.DataFrame:

    required = {
        "date", "ticker", "open", "high",
        "low", "close", "signal",
    }

    if config.stop_mode == "atr":
        required.add(atr_column)

    missing = required - set(df.columns)

    if missing:
        raise ValueError(
            f"Missing columns: {missing}"
        )

    if df.empty:
        raise ValueError("Empty backtest")

    if df["ticker"].nunique(dropna=False) != 1:
        raise ValueError("Expected one ticker")

    if df["ticker"].isna().any():
        raise ValueError("Missing ticker")

    if (
        not math.isfinite(initial_capital)
        or initial_capital <= 0
    ):
        raise ValueError("Invalid capital")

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

    if (
        result["date"].isna().any()
        or result["date"].duplicated().any()
    ):
        raise ValueError("Invalid dates")

    price_cols = ["open", "high", "low", "close"]

    for col in price_cols:
        result[col] = pd.to_numeric(
            result[col], errors="raise"
        ).astype(float)

    prices = result[price_cols]

    if (
        not np.isfinite(prices.to_numpy()).all()
        or (prices <= 0).any().any()
    ):
        raise ValueError("Invalid prices")

    if (
        (result["high"] < result["low"])
        | (result["high"] < result["open"])
        | (result["high"] < result["close"])
        | (result["low"] > result["open"])
        | (result["low"] > result["close"])
    ).any():
        raise ValueError("Invalid OHLC values")

    if not result["signal"].isin([0, 1]).all():
        raise ValueError("Invalid signals")

    # Use only information from the previous close.
    result["target_position"] = (
        result["signal"]
        .shift(1)
        .fillna(0)
        .astype(int)
    )

    if atr_column in result.columns:

        result[atr_column] = pd.to_numeric(
            result[atr_column],
            errors="raise",
        )

        result["previous_atr"] = (
            result[atr_column].shift(1)
        )

    else:
        result["previous_atr"] = np.nan

    cash = float(initial_capital)
    shares = 0.0

    stop_price = np.nan
    highest_price = np.nan

    reentry_blocked = False

    records = []

    for row in result.itertuples(index=False):

        trade = "HOLD"
        exit_reason = None

        execution_price = np.nan
        traded_shares = 0.0
        fee = 0.0

        planned_risk = np.nan
        risk_budget = np.nan

        # A bearish signal resets the re-entry lock.
        if row.target_position == 0:
            reentry_blocked = False

        active_stop = stop_price

        # ------------------------------------------------
        # 1. Manage an existing position
        # ------------------------------------------------

        if shares > 0:

            stop_fill = check_stop_execution(
                open_price=row.open,
                low_price=row.low,
                stop_price=stop_price,
            )

            raw_exit_price = None

            # Overnight stop takes priority.
            if row.open <= stop_price:

                raw_exit_price = row.open
                exit_reason = "STOP_GAP"

            # Strategy exit occurs at the open.
            elif row.target_position == 0:

                raw_exit_price = row.open
                exit_reason = "SIGNAL_EXIT"

            # Otherwise check the intraday stop.
            elif stop_fill is not None:

                raw_exit_price = stop_fill
                exit_reason = "STOP_LOSS"

            if raw_exit_price is not None:

                execution_price = (
                    raw_exit_price * (1 - slippage)
                )

                trade_value = (
                    shares * execution_price
                )

                fee = trade_value * transaction_cost

                cash += trade_value - fee

                traded_shares = -shares
                shares = 0.0

                trade = "SELL"

                stop_price = np.nan
                highest_price = np.nan

                if (
                    exit_reason.startswith("STOP")
                    and row.target_position == 1
                ):
                    reentry_blocked = True

        # ------------------------------------------------
        # 2. Enter a new position
        # ------------------------------------------------

        if (
            shares == 0
            and trade == "HOLD"
            and row.target_position == 1
            and not reentry_blocked
        ):

            atr_ready = (
                config.stop_mode == "fixed"
                or (
                    pd.notna(row.previous_atr)
                    and np.isfinite(row.previous_atr)
                    and row.previous_atr > 0
                )
            )

            if atr_ready:

                entry_price = (
                    row.open * (1 + slippage)
                )

                # Skip entries whose ATR stop would
                # be at or below zero.
                valid_stop = (
                    config.stop_mode == "fixed"
                    or (
                        entry_price
                        > config.atr_multiplier
                        * row.previous_atr
                    )
                )

                if valid_stop:

                    candidate_stop = (
                        calculate_initial_stop(
                            entry_price=entry_price,
                            atr=row.previous_atr,
                            config=config,
                        )
                    )

                    size = calculate_position_size(
                        equity=cash,
                        available_cash=cash,
                        entry_price=entry_price,
                        stop_price=candidate_stop,
                        risk_fraction=(
                            config.risk_fraction
                        ),
                        max_allocation=(
                            config.max_allocation
                        ),
                        transaction_cost=(
                            transaction_cost
                        ),
                        slippage=slippage,
                        fractional_shares=(
                            config.fractional_shares
                        ),
                    )

                    # With daily records, a same-day
                    # round trip needs two order rows.
                    # Record the entry now and handle
                    # same-day stops separately below.

                    if size.quantity > 0:

                        shares = size.quantity

                        execution_price = entry_price

                        trade_value = (
                            shares * execution_price
                        )

                        fee = (
                            trade_value
                            * transaction_cost
                        )

                        cash -= trade_value + fee
                        cash = max(cash, 0.0)

                        traded_shares = shares
                        trade = "BUY"

                        stop_price = candidate_stop
                        active_stop = stop_price

                        highest_price = row.open

                        planned_risk = (
                            size.planned_risk
                        )

                        risk_budget = size.risk_budget

        # ------------------------------------------------
        # 3. Check stop on the entry day
        # ------------------------------------------------

        same_day_exit = False
        same_day_exit_price = np.nan
        same_day_exit_fee = 0.0
        same_day_exit_quantity = 0.0

        if trade == "BUY":

            stop_fill = check_stop_execution(
                row.open,
                row.low,
                stop_price,
            )

            if stop_fill is not None:

                same_day_exit = True

                same_day_exit_price = (
                    stop_fill * (1 - slippage)
                )

                proceeds = (
                    shares * same_day_exit_price
                )

                same_day_exit_fee = (
                    proceeds * transaction_cost
                )

                cash += (
                    proceeds - same_day_exit_fee
                )

                same_day_exit_quantity = -shares

                shares = 0.0

                exit_reason = "STOP_ENTRY_DAY"

                stop_price = np.nan
                highest_price = np.nan

                reentry_blocked = True

        # ------------------------------------------------
        # 4. Update trailing stop at the close
        # ------------------------------------------------

        if shares > 0:

            highest_price = max(
                highest_price, row.high
            )

            current_atr = getattr(
                row, atr_column, np.nan
            )

            stop_price = update_trailing_stop(
                current_stop=stop_price,
                highest_price=highest_price,
                atr=current_atr,
                config=config,
            )

        # ------------------------------------------------
        # 5. Mark account to market
        # ------------------------------------------------

        market_value = shares * row.close
        equity = cash + market_value

        records.append({
            "cash": cash,
            "shares": shares,
            "position": int(shares > 0),

            "trade": trade,
            "traded_shares": traded_shares,
            "execution_price": execution_price,

            "transaction_fee": (
                fee + same_day_exit_fee
            ),

            "primary_order_fee": fee,

            "market_value": market_value,
            "equity": equity,

            "active_stop": active_stop,
            "stop_price": stop_price,

            "exit_reason": exit_reason,

            "planned_risk": planned_risk,
            "risk_budget": risk_budget,

            "reentry_blocked": reentry_blocked,

            "same_day_exit": same_day_exit,
            "same_day_exit_price": (
                same_day_exit_price
            ),
            "same_day_exit_fee": (
                same_day_exit_fee
            ),
            "same_day_exit_quantity": (
                same_day_exit_quantity
            ),

            "capital_exposure": (
                market_value / equity
                if equity > 0 else 0.0
            ),
        })

    result = pd.concat([
        result,
        pd.DataFrame(records),
    ], axis=1)

    previous_equity = (
        result["equity"]
        .shift(1)
        .fillna(initial_capital)
    )

    result["strategy_return"] = (
        result["equity"]
        / previous_equity - 1
    )

    result["cumulative_return"] = (
        result["equity"]
        / initial_capital - 1
    )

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



def extract_risk_orders(
    results: pd.DataFrame,
) -> pd.DataFrame:

    records = []

    for row in results.itertuples(index=False):

        if row.trade in {"BUY", "SELL"}:

            records.append({
                "ticker": row.ticker,
                "strategy": row.strategy,
                "date": row.date,
                "order_sequence": 1,
                "trade": row.trade,
                "traded_shares": row.traded_shares,
                "execution_price": row.execution_price,
                "transaction_fee": row.primary_order_fee,
                "exit_reason": (
                    row.exit_reason
                    if row.trade == "SELL"
                    else None
                ),
            })

        if row.same_day_exit:

            records.append({
                "ticker": row.ticker,
                "strategy": row.strategy,
                "date": row.date,
                "order_sequence": 2,
                "trade": "SELL",
                "traded_shares": (
                    row.same_day_exit_quantity
                ),
                "execution_price": (
                    row.same_day_exit_price
                ),
                "transaction_fee": (
                    row.same_day_exit_fee
                ),
                "exit_reason": "STOP_ENTRY_DAY",
            })

    columns = [
        "ticker",
        "strategy",
        "date",
        "order_sequence",
        "trade",
        "traded_shares",
        "execution_price",
        "transaction_fee",
        "exit_reason",
    ]

    return pd.DataFrame(
        records, columns=columns
    )
