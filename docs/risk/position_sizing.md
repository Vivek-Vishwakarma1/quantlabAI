# Risk-based position sizing

## Concept
Quantity limited by risk budget and available cash/allocation. Entry price already includes slippage.

## Mathematical foundation

$$
q=\min\left(\frac{Vr}{p(1+c)-s(1-l)(1-c)},\frac{\min(C,Va)}{p(1+c)}\right)
$$

## Worked example
Equity/cash $10,000, risk 1%, entry $100, stop $95, zero costs: 20 shares, $2,000 allocation, $100 planned risk.

## Interpretation and limitations
V equity, r risk fraction, p entry, c fee, s stop, l exit slippage, C cash, a allocation cap. Gaps can exceed budget; fractional shares optional.

## QuantLab implementation
`quantlab/risk/ and quantlab/backtesting/`
