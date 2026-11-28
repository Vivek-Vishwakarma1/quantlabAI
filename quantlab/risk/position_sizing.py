
import math
from dataclasses import dataclass


@dataclass(frozen=True)
class PositionSize:

    quantity: float
    risk_budget: float
    risk_per_share: float
    capital_required: float
    planned_risk: float
    stop_price: float


def calculate_position_size(
    equity: float,
    available_cash: float,
    entry_price: float,
    stop_price: float,
    risk_fraction: float = 0.01,
    max_allocation: float = 1.0,
    transaction_cost: float = 0.001,
    slippage: float = 0.0005,
    fractional_shares: bool = True,
) -> PositionSize:

    values = [
        equity,
        available_cash,
        entry_price,
        stop_price,
        risk_fraction,
        max_allocation,
        transaction_cost,
        slippage,
    ]

    if not all(math.isfinite(v) for v in values):
        raise ValueError("Inputs must be finite")

    if equity <= 0 or available_cash < 0:
        raise ValueError("Invalid account balance")

    if not 0 < stop_price < entry_price:
        raise ValueError("Invalid stop price")

    if not 0 < risk_fraction <= 1:
        raise ValueError("Invalid risk fraction")

    if not 0 < max_allocation <= 1:
        raise ValueError("Invalid maximum allocation")

    if not 0 <= transaction_cost < 1:
        raise ValueError("Invalid transaction cost")

    if not 0 <= slippage < 1:
        raise ValueError("Invalid slippage")

    risk_budget = equity * risk_fraction

    # Entry price already includes entry slippage.
    entry_cost_per_share = (
        entry_price * (1 + transaction_cost)
    )

    # Estimate net proceeds at the stop.
    estimated_stop_fill = (
        stop_price * (1 - slippage)
    )

    exit_proceeds_per_share = (
        estimated_stop_fill
        * (1 - transaction_cost)
    )

    risk_per_share = (
        entry_cost_per_share
        - exit_proceeds_per_share
    )

    risk_quantity = (
        risk_budget / risk_per_share
    )

    allocation_budget = min(
        available_cash,
        equity * max_allocation,
    )

    affordable_quantity = (
        allocation_budget
        / entry_cost_per_share
    )

    quantity = min(
        risk_quantity,
        affordable_quantity,
    )

    if not fractional_shares:
        quantity = math.floor(quantity)

    return PositionSize(
        quantity=quantity,
        risk_budget=risk_budget,
        risk_per_share=risk_per_share,
        capital_required=(
            quantity * entry_cost_per_share
        ),
        planned_risk=(
            quantity * risk_per_share
        ),
        stop_price=stop_price,
    )
