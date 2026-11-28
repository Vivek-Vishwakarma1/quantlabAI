# SMA with ATR trailing stop

## Objective and style
Daily long-only swing trend following with risk-controlled sizing.

## Entry
SMA20 above SMA50 at prior close; enter next open when flat and eligible. ATR variants use prior-session ATR.

## Stop formula

$$
S_{t+1}=\max(S_t,H_t-2ATR_t)
$$

Initial stop 92; highest high 120, ATR 5 gives next-session stop 110.

## Position sizing
Default risk budget 1% of equity; allocation cap 100%, fee 0.1%, slippage 0.05%. See position sizing notes for exact cost-aware formula. With $10,000 equity and $5 stop distance, ignoring costs, buy 20 shares.

## Exit and re-entry
Bearish SMA signal exits next open. Gap through stop exits at open; otherwise low touching stop exits at stop, before slippage. Same-day stop possible. After stop, wait for bearish signal reset before re-entry. Only trailing variant updates stop using highest high since entry and current ATR, effective next session.

## Strengths and limitations
May reduce exposure and losses; may also miss recoveries. Fixed stop ignores volatility; ATR adapts but cannot forecast gaps. Smaller positions can explain apparent risk improvement independently of exit quality.

## Implementation
`quantlab/backtesting/risk_engine.py`, `quantlab/risk/risk_controls.py`, `quantlab/risk/position_sizing.py`.

## Research status
Experimental; results not verified here. Compare on identical dates with baseline and exposure-matched benchmark.
