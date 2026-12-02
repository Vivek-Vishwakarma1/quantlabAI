
# QuantLab AI — Project Context

## Project Objective

QuantLab AI is a personal multi-market quantitative investment research platform supporting:

- US, German and Indian equity markets.
- Technical analysis and swing trading.
- Fundamental analysis and long-term investing.
- Quantitative backtesting and risk management.
- Portfolio construction and performance analysis.
- Future AI-assisted investment research.

## Research Universe

The platform maintains a broad stock master across supported markets.

Users can dynamically select research stocks based on market capitalization, liquidity, sector, volatility and other configurable criteria.

The research universe size is not fixed. Users can independently configure the number of large-, mid- and small-cap stocks for each market.

Detailed historical market data and financial statements are collected only for selected stocks.

### Initial US backtest sample

- AAPL
- AMZN
- GOOGL
- MSFT
- NVDA

## Development Progress

### Day 1 — Project Foundation

Status: Completed

Python project structure, configuration,
dependencies and Git setup.

### Day 2 — Market Data Engineering

Status: Completed

- Yahoo Finance ingestion
- Daily OHLCV data
- Adjusted prices
- Market data validation
- Parquet storage

### Day 3 — Feature Engineering

Status: Completed

Implemented indicators:

- Daily returns
- SMA 20, 50 and 200
- EMA 12 and 26
- RSI 14
- MACD
- MACD signal and histogram
- Annualized volatility 20
- Momentum 20 and 60

### Day 4 — Backtesting Engine

Status: Completed

- Buy and Hold benchmark
- SMA 20/50 crossover strategy
- Next-session opening execution
- Transaction costs
- Slippage
- Equity curves
- Performance metrics
- Trade history

### Day 5 Part 1 — Risk Analytics

Status: Completed

- Historical VaR
- Historical CVaR
- Sharpe ratio
- Sortino ratio
- Calmar ratio
- Maximum drawdown
- Drawdown duration
- Rolling risk metrics
- Trade reconstruction
- Win rate
- Profit factor
- Payoff ratio
- Expectancy

### Day 5 Part 2 — Active Risk Management

Status: Implementation introduced; verify repository.

- True Range
- ATR 14
- Wilder smoothing
- Risk-based position sizing
- Fixed stop-loss
- ATR stop-loss
- ATR trailing stop
- Overnight gap handling
- Same-day order sequencing
- Risk experiment pipeline

Do not assume all tests and experiments are complete.

### Frontend Phase 1

Status: Completed by user.

- Streamlit application
- Overview page
- Sidebar navigation
- Dark theme
- Parquet data loader
- Strategy Library
- Markdown documentation

### Frontend Phase 2

Status: In progress.

- Knowledge Hub
- Financial indicator documentation
- Risk management documentation
- Interactive financial calculators
- Research journal

Known issue:

The Strategy Library previously displayed:

"Documentation for this strategy has not been created yet."

Inspect application navigation, documentation paths,
available Markdown files and legacy strategy library code.

## Research Findings

The initial SMA 20/50 backtest underperformed Buy and
Hold in total return and Sharpe ratio for all five stocks.

It reduced annualized volatility for all five stocks.

The results are limited to a small, selected universe
of successful technology companies.

The risk-controlled variants have not yet been
independently verified.

## Default Research Assumptions

- Initial capital: 10,000 USD per simulation
- Transaction cost: 0.1% per order
- Slippage: 0.05% per order
- Long-only positions
- No leverage
- Daily market data
- 252 trading sessions per year
- No interest on uninvested cash
- ATR period: 14 sessions
- ATR multiplier: 2
- Experimental risk budget: 1% of equity

Verify these assumptions against the actual code.

## Primary Data Locations

- data/raw/
- data/processed/
- data/backtests/
- data/risk/
- data/risk/experiments/

## Current Development Priority

Build the multi-market data foundation before implementing additional swing trading strategies.

U1 — Multi-Market Stock Master is implemented and verified with local fixtures. A refresh with actual exchange exports remains pending.

Existing technical indicators, backtesting engines and risk management modules must remain operational during the migration.
