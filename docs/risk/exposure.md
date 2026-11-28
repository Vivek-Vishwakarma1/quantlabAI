# Market and capital exposure

## Concept
Market exposure counts sessions with an open position; capital exposure measures invested equity fraction.

## Mathematical foundation

$$
E_m=\mathrm{mean}(I_{shares>0}),\quad E_c=\mathrm{mean}(MV_t/V_t)
$$

## Worked example
Invest 20% of equity for 5 of 10 sessions: market exposure 50%, capital exposure 10%, assuming constant weights.

## Interpretation and limitations
End-of-day measure misses intraday-only trades; cash exposure is 1 minus market exposure, not necessarily cash weight.

## QuantLab implementation
`quantlab/risk/ and quantlab/backtesting/`
