# Drawdown and duration

## Concept
Decline from running equity peak, including initial capital.

## Mathematical foundation

$$
DD_t=V_t/\max(V_0,\ldots,V_t)-1
$$

## Worked example
Equity 100, 120, 90, 110, 120: drawdowns 0, 0, −25%, −8.33%, 0; maximum underwater duration 2 sessions.

## Interpretation and limitations
Unrealized losses matter for capital recovery; a 25% loss needs 33.33% gain. Duration includes unfinished drawdowns.

## QuantLab implementation
`quantlab/risk/ and quantlab/backtesting/`
