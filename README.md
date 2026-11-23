## Technical Indicators and Calculations

The project calculates the following technical indicators from historical daily stock market data.

### 1. Daily Return

Measures the percentage change in the closing price compared to the previous trading session.

**Formula:**

$$
Return_t = \frac{Close_t}{Close_{t-1}} - 1
$$

**Example:**

If yesterday's closing price was `$100` and today's closing price is `$105`, the daily return is **5%**.

### 2. Simple Moving Average (SMA 20)

Calculates the average closing price over the last **20 trading sessions**.

Used to identify short-term price trends and smooth out daily price fluctuations.

### 3. Relative Strength Index (RSI 14)

A momentum indicator that measures the magnitude of recent price changes on a scale from **0 to 100**.

- **RSI > 70:** Commonly considered overbought territory.
- **RSI < 30:** Commonly considered oversold territory.
- **RSI between 30 and 70:** Generally considered the neutral range.

These are conventional reference levels, not reliable standalone trading signals.

### 4. Moving Average Convergence Divergence (MACD)

A trend-following momentum indicator calculated using exponential moving averages (EMA).

- **MACD Line:** Difference between the 12-period EMA and 26-period EMA.
- **Signal Line:** 9-period EMA of the MACD line.
- **MACD Histogram:** Difference between the MACD line and the signal line.

### 5. Volatility (20-Day)

Measures the variability of daily returns over the previous **20 trading sessions**.

Calculated as the standard deviation of daily returns and annualized using 252 trading days.

**Formula:**

```math
Volatility_{20} = \sigma(Return_{20}) \times \sqrt{252}
```

A higher volatility indicates larger price fluctuations, while lower volatility indicates relatively stable price movements.

---

**Note:** All indicators are calculated using historical daily market data. They are intended for quantitative analysis and exploratory research, not as standalone investment recommendations.
