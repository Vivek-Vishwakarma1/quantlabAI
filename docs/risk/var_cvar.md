# Historical VaR and CVaR

## Concept
Historical loss quantile and mean loss in the lower return tail.

## Mathematical foundation

$$
VaR_{95}=-Q_{0.05}(r),\quad CVaR_{95}=-E[r\mid r\le Q_{0.05}(r)]
$$

## Worked example
Returns −10%, −4%, 0%, 2%, 5%: linear 5th percentile −8.8%, VaR 8.8%, CVaR 10%. On $10,000: $880 and $1,000.

## Interpretation and limitations
Not maximum possible loss; quantile interpolation and ties affect tail size. Dollar estimates use final equity. 99% versions also implemented.

## QuantLab implementation
`quantlab/risk/ and quantlab/backtesting/`
