
# Simple Moving Average Crossover

## 1. Introduction

The SMA Crossover is a trend-following strategy.

It attempts to identify bullish and bearish
market trends by comparing a short-term
moving average with a longer-term moving average.

## 2. Investment Style

- Primary style: Swing and medium-term trading
- Data frequency: Daily
- Strategy type: Trend following
- Position direction: Long only

## 3. Mathematical Foundation

### Simple Moving Average

$$
SMA_n(t) =
\frac{1}{n}
\sum_{i=0}^{n-1} P_{t-i}
$$

Where:

- n: Moving average window
- P: Closing price
- t: Current trading session

### Trading Signal

$$
Signal_t =
\begin{cases}
1, & SMA_{20}(t) > SMA_{50}(t) \\
0, & SMA_{20}(t) \leq SMA_{50}(t)
\end{cases}
$$

A signal of 1 represents a long position.

A signal of 0 represents a cash position.

## 4. Entry Rules

The fast moving average must be above
the slow moving average.

Both moving averages must be available.

The order is executed at the next
trading session's opening price.

## 5. Exit Rules

Exit when the fast moving average is
equal to or below the slow moving average.

Execute the sale at the next session's open.

## 6. Default Parameters

| Parameter | Value |
|---|---|
| Fast SMA | 20 sessions |
| Slow SMA | 50 sessions |
| Initial capital | $10,000 |
| Transaction fee | 0.1% per order |
| Slippage | 0.05% per order |
| Position allocation | Available capital |

## 7. Numerical Example

| Day | SMA 20 | SMA 50 | Signal |
|---|---:|---:|---:|
| Monday | 98 | 100 | 0 |
| Tuesday | 99 | 100 | 0 |
| Wednesday | 101 | 100 | 1 |
| Thursday | 103 | 101 | 1 |
| Friday | 100 | 102 | 0 |

The bullish signal appears on Wednesday.

The entry executes on Thursday morning.

The bearish signal appears on Friday.

The exit executes on the next trading session.

## 8. Advantages

- Simple and interpretable
- Systematic entry and exit decisions
- Potential protection during sustained downtrends
- Easy to backtest

## 9. Disadvantages

- Moving averages are lagging indicators
- False signals during sideways markets
- Potentially misses rapid market recoveries
- Frequent trading increases costs
- No fundamental company analysis

## 10. Python Implementation

quantlab/strategies/sma_crossover.py

quantlab/backtesting/engine.py

quantlab/backtesting/backtest_pipeline.py

## 11. Initial Research Results

| Ticker | SMA CAGR | Buy and Hold CAGR |
|---|---:|---:|
| AAPL | 14.01% | 28.48% |
| AMZN | 3.61% | 20.33% |
| GOOGL | 14.08% | 21.08% |
| MSFT | 10.34% | 24.51% |
| NVDA | 28.02% | 47.30% |

Research period:
February 2017 to November 2026.

The SMA strategy underperformed Buy and Hold
in total return and Sharpe ratio for all five stocks.

It nevertheless reduced annualized volatility
for all five stocks.

## 12. Trade Analytics Findings

- Completed trades: 132
- Winning trades: 63
- Losing trades: 69
- Win rate: 47.73%
- Average time invested: approximately 66.64%

The strategy demonstrated positive historical
returns but did not outperform the passive
benchmark in this selected stock universe.

## 13. Research Hypotheses

Possible explanations for underperformance:

- Delayed entry and exit signals
- False signals in sideways markets
- Transaction costs
- Missed market recoveries
- Time spent holding cash

These are hypotheses requiring further testing.

## 14. Future Improvements

- Alternative moving average windows
- Volatility-sensitive position sizing
- ATR stop-loss
- Market regime filters
- Exposure-matched benchmark comparisons
- Walk-forward validation
