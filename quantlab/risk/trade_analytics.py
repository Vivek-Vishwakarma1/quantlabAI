
import numpy as np
import pandas as pd


TRADE_COLUMNS = [
    "ticker",
    "strategy",
    "entry_date",
    "exit_date",
    "entry_price",
    "exit_price",
    "quantity",
    "entry_cost",
    "exit_proceeds",
    "total_fees",
    "net_pnl",
    "trade_return",
    "holding_days",
]



def reconstruct_completed_trades(
    orders: pd.DataFrame,
) -> pd.DataFrame:
    """
    Convert individual BUY and SELL orders
    into completed round-trip trades.

    Supports:
    - Long-only positions
    - Full entry and full exit
    - Same-day entry and exit
    - Multiple tickers and strategies
    """

    # 1. Validate required columns
    required = {
        "ticker",
        "strategy",
        "date",
        "trade",
        "traded_shares",
        "execution_price",
        "transaction_fee",
    }

    missing = required - set(orders.columns)

    if missing:
        raise ValueError(f"Missing columns: {missing}")

    orders = orders.copy()

    # 2. Convert dates
    orders["date"] = pd.to_datetime(
        orders["date"], utc=True
    )

    # 3. Keep only executed orders
    orders = orders.loc[
        orders["trade"].isin(["BUY", "SELL"])
    ].copy()

    # 4. Validate numeric columns
    numeric_columns = [
        "traded_shares",
        "execution_price",
        "transaction_fee",
    ]

    for col in numeric_columns:
        orders[col] = pd.to_numeric(
            orders[col],
            errors="raise",
        )

    if not np.isfinite(
        orders[numeric_columns].to_numpy()
    ).all():
        raise ValueError("Invalid order values")

    if (
        (orders["execution_price"] <= 0).any()
        or (orders["transaction_fee"] < 0).any()
    ):
        raise ValueError("Invalid price or fee")

    # 5. Support same-day BUY and SELL orders
    if "order_sequence" not in orders.columns:
        orders["order_sequence"] = 1

    orders["order_sequence"] = pd.to_numeric(
        orders["order_sequence"],
        errors="raise",
    )

    sequence = orders["order_sequence"]

    if (
        not np.isfinite(sequence).all()
        or (sequence <= 0).any()
        or (sequence % 1 != 0).any()
    ):
        raise ValueError("Invalid order sequence")

    order_keys = [
        "ticker",
        "strategy",
        "date",
        "order_sequence",
    ]

    if orders[order_keys].isna().any().any():
        raise ValueError("Missing order identifiers")

    if orders.duplicated(order_keys).any():
        raise ValueError("Duplicate order identifiers")

    orders = orders.sort_values(order_keys)

    # 6. Initialize completed trades
    completed_trades = []

    # 7. Process each ticker and strategy
    for (ticker, strategy), group in orders.groupby(
        ["ticker", "strategy"]
    ):

        entry = None

        for row in group.itertuples(index=False):

            # Process BUY order
            if row.trade == "BUY":

                if entry is not None:
                    raise ValueError(
                        f"Repeated BUY: {ticker}, {strategy}"
                    )

                if row.traded_shares <= 0:
                    raise ValueError("Invalid BUY quantity")

                quantity = float(row.traded_shares)

                entry_cost = (
                    quantity * row.execution_price
                    + row.transaction_fee
                )

                entry = {
                    "date": row.date,
                    "price": row.execution_price,
                    "quantity": quantity,
                    "fee": row.transaction_fee,
                    "cost": entry_cost,
                }

            # Process SELL order
            elif row.trade == "SELL":

                if entry is None:
                    raise ValueError(
                        f"SELL without BUY: {ticker}, {strategy}"
                    )

                if row.traded_shares >= 0:
                    raise ValueError("Invalid SELL quantity")

                quantity = abs(row.traded_shares)

                if not np.isclose(
                    quantity,
                    entry["quantity"],
                    rtol=1e-8,
                    atol=1e-10,
                ):
                    raise ValueError(
                        "Partial exits are not supported"
                    )

                # Calculate net sale proceeds
                exit_proceeds = (
                    quantity * row.execution_price
                    - row.transaction_fee
                )

                # Calculate realized profit or loss
                net_pnl = (
                    exit_proceeds - entry["cost"]
                )

                trade_return = (
                    net_pnl / entry["cost"]
                )

                holding_days = (
                    row.date.date()
                    - entry["date"].date()
                ).days

                # Save completed trade
                completed_trades.append({
                    "ticker": ticker,
                    "strategy": strategy,
                    "entry_date": entry["date"],
                    "exit_date": row.date,
                    "entry_price": entry["price"],
                    "exit_price": row.execution_price,
                    "quantity": quantity,
                    "entry_cost": entry["cost"],
                    "exit_proceeds": exit_proceeds,
                    "total_fees": (
                        entry["fee"]
                        + row.transaction_fee
                    ),
                    "net_pnl": net_pnl,
                    "trade_return": trade_return,
                    "holding_days": holding_days,
                })

                # Reset position after full exit
                entry = None

        # Any remaining entry represents an open
        # position, not a completed trade.

    return pd.DataFrame(
        completed_trades,
        columns=TRADE_COLUMNS,
    )


def calculate_trade_metrics(
    trades: pd.DataFrame,
) -> dict:
    """Calculate statistics for completed trades."""

    if trades.empty:
        return {
            "completed_trades": 0,
            "winning_trades": 0,
            "losing_trades": 0,
            "breakeven_trades": 0,
            "win_rate": np.nan,
            "average_win": np.nan,
            "average_loss": np.nan,
            "payoff_ratio": np.nan,
            "profit_factor": np.nan,
            "expectancy": np.nan,
            "expectancy_usd": np.nan,
            "total_realized_pnl": 0.0,
            "average_holding_days": np.nan,
            "median_holding_days": np.nan,
            "completed_trade_fees": 0.0,
            "largest_win": np.nan,
            "largest_loss": np.nan,
        }

    for col in ["ticker", "strategy"]:
        if col in trades and trades[col].nunique() != 1:
            raise ValueError(
                "Expected one ticker and strategy"
            )

    pnl = trades["net_pnl"]

    winners = trades.loc[pnl > 0]
    losers = trades.loc[pnl < 0]

    total_trades = len(trades)

    average_win = winners["trade_return"].mean()
    average_loss = losers["trade_return"].mean()

    gross_profit = winners["net_pnl"].sum()
    gross_loss = abs(losers["net_pnl"].sum())

    if gross_loss > 0:
        profit_factor = gross_profit / gross_loss
    elif gross_profit > 0:
        profit_factor = np.inf
    else:
        profit_factor = np.nan

    payoff_ratio = (
        average_win / abs(average_loss)
        if pd.notna(average_loss)
        and average_loss != 0
        else np.nan
    )

    return {
        "completed_trades": total_trades,
        "winning_trades": len(winners),
        "losing_trades": len(losers),

        "breakeven_trades": (
            total_trades - len(winners) - len(losers)
        ),

        "win_rate": len(winners) / total_trades,

        "average_win": average_win,
        "average_loss": average_loss,
        "payoff_ratio": payoff_ratio,
        "profit_factor": profit_factor,

        "expectancy": trades["trade_return"].mean(),
        "expectancy_usd": pnl.mean(),

        "total_realized_pnl": pnl.sum(),

        "average_holding_days": (
            trades["holding_days"].mean()
        ),

        "median_holding_days": (
            trades["holding_days"].median()
        ),

        "completed_trade_fees": (
            trades["total_fees"].sum()
        ),

        "largest_win": winners["trade_return"].max(),
        "largest_loss": losers["trade_return"].min(),
    }
