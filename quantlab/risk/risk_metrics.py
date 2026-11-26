
import numpy as np
import pandas as pd


TRADING_DAYS = 252


def _validate_returns(returns):
    """Convert returns into a validated numeric Series."""

    returns = pd.to_numeric(
        pd.Series(returns), errors="raise"
    ).dropna().astype(float)

    if not np.isfinite(returns).all():
        raise ValueError("Returns must be finite")

    if (returns < -1).any():
        raise ValueError("Returns cannot be below -100%")

    return returns


def historical_var(returns, confidence=0.95):
    """Historical VaR, expressed as a loss fraction."""

    if not 0 < confidence < 1:
        raise ValueError("Invalid confidence level")

    returns = _validate_returns(returns)

    if returns.empty:
        return np.nan

    quantile = returns.quantile(1 - confidence)

    return float(-quantile)


def historical_cvar(returns, confidence=0.95):
    """Historical Expected Shortfall using tail observations."""

    if not 0 < confidence < 1:
        raise ValueError("Invalid confidence level")

    returns = _validate_returns(returns)

    if returns.empty:
        return np.nan

    threshold = returns.quantile(1 - confidence)

    tail_returns = returns.loc[
        returns <= threshold
    ]

    return float(-tail_returns.mean())


def downside_volatility(
    returns,
    risk_free_rate=0.0,
):
    """Annualized downside deviation."""

    returns = _validate_returns(returns)

    if returns.empty:
        return np.nan

    if risk_free_rate <= -1:
        raise ValueError("Invalid risk-free rate")

    daily_target = (
        (1 + risk_free_rate) ** (1 / TRADING_DAYS)
        - 1
    )

    downside = np.minimum(
        returns - daily_target, 0
    )

    return float(
        np.sqrt(np.mean(downside ** 2))
        * np.sqrt(TRADING_DAYS)
    )


def sortino_ratio(
    returns,
    risk_free_rate=0.0,
):

    returns = _validate_returns(returns)

    if returns.empty:
        return np.nan

    annual_downside = downside_volatility(
        returns, risk_free_rate
    )

    if annual_downside == 0:
        return np.nan

    daily_target = (
        (1 + risk_free_rate) ** (1 / TRADING_DAYS)
        - 1
    )

    annual_excess_return = (
        (returns - daily_target).mean()
        * TRADING_DAYS
    )

    return float(
        annual_excess_return / annual_downside
    )


def calculate_drawdown_duration(
    drawdown,
    tolerance=1e-10,
):
    """Consecutive sessions below the equity peak."""

    drawdown = pd.to_numeric(
        pd.Series(drawdown), errors="raise"
    )

    if drawdown.isna().any():
        raise ValueError("Missing drawdown values")

    if not np.isfinite(drawdown).all():
        raise ValueError("Invalid drawdown values")

    if (drawdown > tolerance).any():
        raise ValueError("Drawdown cannot be positive")

    underwater = drawdown < -tolerance

    groups = (~underwater).cumsum()

    duration = (
        underwater.astype(int)
        .groupby(groups)
        .cumsum()
    )

    return duration


def rolling_sharpe_ratio(
    returns,
    window=63,
    risk_free_rate=0.0,
):
    """Rolling annualized Sharpe ratio."""

    if window < 2:
        raise ValueError("Window must be at least 2")

    if risk_free_rate <= -1:
        raise ValueError("Invalid risk-free rate")

    returns = pd.to_numeric(
        pd.Series(returns), errors="raise"
    ).astype(float)

    daily_target = (
        (1 + risk_free_rate) ** (1 / TRADING_DAYS)
        - 1
    )

    excess_returns = returns - daily_target

    rolling_mean = excess_returns.rolling(
        window, min_periods=window
    ).mean()

    rolling_std = excess_returns.rolling(
        window, min_periods=window
    ).std()

    rolling_std = rolling_std.replace(0, np.nan)

    return (
        rolling_mean / rolling_std
        * np.sqrt(TRADING_DAYS)
    )


def calculate_risk_metrics(
    df,
    risk_free_rate=0.0,
):
    """Calculate risk metrics for one backtest."""

    required = {
        "date", "strategy_return",
        "drawdown", "equity", "position",
    }

    missing = required - set(df.columns)

    if missing:
        raise ValueError(f"Missing columns: {missing}")

    if df.empty:
        raise ValueError("Backtest is empty")

    for col in ["ticker", "strategy"]:
        if col in df and df[col].nunique(dropna=False) != 1:
            raise ValueError(
                "Expected one ticker and strategy"
            )

    df = df.sort_values("date").copy()

    # Exclude the artificial first-session return.
    returns = df["strategy_return"].iloc[1:]

    duration = calculate_drawdown_duration(
        df["drawdown"]
    )

    var_95 = historical_var(returns, 0.95)
    cvar_95 = historical_cvar(returns, 0.95)

    final_equity = float(df["equity"].iloc[-1])

    return {
        "var_95": var_95,
        "var_99": historical_var(returns, 0.99),

        "cvar_95": cvar_95,
        "cvar_99": historical_cvar(returns, 0.99),

        "var_95_usd": var_95 * final_equity,
        "cvar_95_usd": cvar_95 * final_equity,

        "sortino_ratio": sortino_ratio(
            returns, risk_free_rate
        ),

        "downside_volatility": downside_volatility(
            returns, risk_free_rate
        ),

        "max_drawdown": float(
            df["drawdown"].min()
        ),

        "max_drawdown_duration": int(
            duration.max()
        ),

        "current_drawdown_duration": int(
            duration.iloc[-1]
        ),

        "market_exposure": float(
            df["position"].mean()
        ),

        "cash_exposure": float(
            1 - df["position"].mean()
        ),

        "worst_daily_return": float(
            returns.min()
        ),

        "best_daily_return": float(
            returns.max()
        ),

        "risk_observations": int(
            returns.count()
        ),
    }
