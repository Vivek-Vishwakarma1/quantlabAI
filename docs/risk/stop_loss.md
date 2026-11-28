# Stop execution and trailing stops

## Concept
Long-only stop triggers when open or low breaches active stop; gap fills at open before slippage.

## Mathematical foundation

$$
S_{fixed}=p(1-d),\quad S_{ATR}=p-kATR,\quad S_{trail,t}=\max(S_{t-1},H_t-kATR_t)
$$

## Worked example
Entry 100, ATR 2.5, multiplier 2: stop 95. Next open 90 means raw exit 90, not 95. Highest high 110 and ATR 3 gives trailing stop 104 for next session.

## Interpretation and limitations
Daily OHLC cannot resolve full intraday path. Trailing update uses close-known information for next session. Stop exit blocks re-entry until signal resets.

## QuantLab implementation
`quantlab/risk/ and quantlab/backtesting/`
