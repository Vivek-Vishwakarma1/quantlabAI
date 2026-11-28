# Sortino and downside volatility

## Concept
Penalizes returns below a daily target, including zero contributions on other days.

## Mathematical foundation

$$
D=\sqrt{252\,\mathrm{mean}(\min(r-r_f,0)^2)},\quad Sortino=252\overline{r-r_f}/D
$$

## Worked example
Returns +2%, −1%, +2%, −1%: downside volatility 11.22%, Sortino 11.22 at zero target.

## Interpretation and limitations
Tiny sample makes annualization misleading; undefined when downside is zero.

## QuantLab implementation
`quantlab/risk/ and quantlab/backtesting/`
