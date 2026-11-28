# Trade analytics

## Concept
Completed full BUY/SELL pairs, net of fees. Open positions excluded.

## Mathematical foundation

$$
PnL=q(p_{sell}-p_{buy})-f_b-f_s,\quad R=PnL/(qp_{buy}+f_b)
$$

## Worked example
20 shares bought at 100 and sold at 95, fees $2 each: P&L −104, return −5.19%. Four trades +100,+50,−40,−10: win rate 50%, profit factor 3, dollar expectancy $25.

## Interpretation and limitations
Payoff ratio = mean winning return / absolute mean losing return; return expectancy = mean trade return. Holding days are calendar days. Profit factor undefined with no trades, infinite with profits and no losses. Largest win/loss, median holding days, realized P&L and fees also recorded.

## QuantLab implementation
`quantlab/risk/ and quantlab/backtesting/`
