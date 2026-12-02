
# Day 4 — SMA Crossover Research

## Research Question

Can a simple SMA 20/50 crossover strategy
outperform a passive Buy and Hold strategy?

## Stock Universe

- AAPL
- AMZN
- GOOGL
- MSFT
- NVDA

## Experimental Configuration

- Daily adjusted OHLCV data
- Initial capital: $10,000 per simulation
- Fast SMA: 20 sessions
- Slow SMA: 50 sessions
- Transaction fee: 0.1% per order
- Slippage: 0.05% per order
- Long-only positions
- No leverage
- Next-session execution
- No interest on uninvested cash

## Historical Results

| Ticker | SMA CAGR | B&H CAGR | SMA Sharpe | B&H Sharpe |
|---|---:|---:|---:|---:|
| AAPL | 14.01% | 28.48% | 0.734 | 1.001 |
| AMZN | 3.61% | 20.33% | 0.267 | 0.719 |
| GOOGL | 14.08% | 21.08% | 0.720 | 0.785 |
| MSFT | 10.34% | 24.51% | 0.574 | 0.920 |
| NVDA | 28.02% | 47.30% | 0.841 | 1.028 |

## Findings

1. SMA underperformed Buy and Hold in CAGR
   for all five stocks.

2. SMA underperformed Buy and Hold in Sharpe
   ratio for all five stocks.

3. SMA reduced annualized volatility for
   all five stocks.

4. Lower volatility did not automatically
   produce superior risk-adjusted returns.

5. Reduced market exposure may explain
   some of the underperformance.

## Limitations

- Small and concentrated stock universe.
- Selection of successful technology companies.
- No delisted companies.
- Simplified transaction cost assumptions.
- No genuinely untouched historical test set.
- Independent stock simulations, not a portfolio.

## Research Decision

Retain SMA 20/50 as a baseline strategy.

Do not deploy real capital based solely
on these historical results.

## Future Research

- Exposure-matched passive benchmarks
- Volatility targeting
- Correlation and concentration analysis
- Market regime filters
- Transaction cost sensitivity
- Walk-forward validation
