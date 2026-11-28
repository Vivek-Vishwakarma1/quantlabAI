# Transaction fees and slippage

## Concept
Fees charged on executed notional; slippage worsens raw execution price.

## Mathematical foundation

$$
p_b=p(1+l),\quad p_s=p(1-l),\quad fee=q p_{fill}c
$$

## Worked example
Raw price 100, slippage 0.05%, fee 0.1%, buy 10 shares: fill 100.05, fee 1.0005, total 1001.5005.

## Interpretation and limitations
Constant costs simplify actual spreads, liquidity and broker charges.

## QuantLab implementation
`quantlab/risk/ and quantlab/backtesting/`
