
import math
from dataclasses import dataclass


@dataclass(frozen=True)
class RiskConfig:

    risk_fraction: float = 0.01
    max_allocation: float = 1.0

    stop_mode: str = "atr"
    fixed_stop_pct: float = 0.05

    atr_multiplier: float = 2.0
    trailing_stop: bool = False

    fractional_shares: bool = True

    def __post_init__(self):

        if not 0 < self.risk_fraction <= 1:
            raise ValueError("Invalid risk fraction")

        if not 0 < self.max_allocation <= 1:
            raise ValueError("Invalid allocation")

        if self.stop_mode not in {"fixed", "atr"}:
            raise ValueError("Invalid stop mode")

        if not 0 < self.fixed_stop_pct < 1:
            raise ValueError("Invalid fixed stop")

        if (
            not math.isfinite(self.atr_multiplier)
            or self.atr_multiplier <= 0
        ):
            raise ValueError("Invalid ATR multiplier")


def calculate_initial_stop(
    entry_price: float,
    atr: float,
    config: RiskConfig,
) -> float:

    if not math.isfinite(entry_price) or entry_price <= 0:
        raise ValueError("Invalid entry price")

    if config.stop_mode == "fixed":

        stop_price = (
            entry_price
            * (1 - config.fixed_stop_pct)
        )

    else:

        if not math.isfinite(atr) or atr <= 0:
            raise ValueError("Invalid ATR")

        stop_price = (
            entry_price
            - config.atr_multiplier * atr
        )

    if not 0 < stop_price < entry_price:
        raise ValueError("Invalid calculated stop")

    return stop_price


def check_stop_execution(
    open_price: float,
    low_price: float,
    stop_price: float,
):
    """
    Return the simulated stop fill before slippage.

    Return None if the stop was not reached.
    """

    values = [open_price, low_price, stop_price]

    if not all(
        math.isfinite(v) and v > 0
        for v in values
    ):
        raise ValueError("Invalid stop inputs")

    if low_price > open_price:
        raise ValueError("Low cannot exceed open")

    # Overnight gap
    if open_price <= stop_price:
        return open_price

    # Intraday stop breach
    if low_price <= stop_price:
        return stop_price

    return None


def update_trailing_stop(
    current_stop: float,
    highest_price: float,
    atr: float,
    config: RiskConfig,
) -> float:

    if not config.trailing_stop:
        return current_stop

    if config.stop_mode == "fixed":

        candidate = (
            highest_price
            * (1 - config.fixed_stop_pct)
        )

    else:

        if not math.isfinite(atr) or atr <= 0:
            return current_stop

        candidate = (
            highest_price
            - config.atr_multiplier * atr
        )

    # A long-position trailing stop
    # must never move downward.
    return max(current_stop, candidate)
