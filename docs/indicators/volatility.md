# Realized volatility

## Concept
Rolling sample standard deviation of daily returns, annualized using 252 sessions.

## Mathematical foundation

$$
\sigma_{ann}=s(r_{t-19:t})\sqrt{252}
$$

## Worked example
Daily standard deviation 2% gives annualized volatility 31.75%.

## Interpretation and limitations
Square-root scaling is an approximation; volatility treats gains and losses equally.

## QuantLab implementation
`quantlab/features/price_features.py`
