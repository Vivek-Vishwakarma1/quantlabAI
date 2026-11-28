# Sharpe ratio

## Concept
Annualized arithmetic excess return divided by annualized return volatility.

## Mathematical foundation

$$
S=\sqrt{252}\,\frac{\overline{r-r_f}}{s(r-r_f)}
$$

## Worked example
Daily mean 0.1%, daily standard deviation 2%, zero risk-free rate: Sharpe 0.794.

## Interpretation and limitations
Not a guarantee; undefined at zero volatility. Rolling Sharpe uses a 63-session window by default.

## QuantLab implementation
`quantlab/risk/ and quantlab/backtesting/`
