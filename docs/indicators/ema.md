# Exponential moving average

## Concept
Recent prices receive more weight. Windows 12 and 26.

## Mathematical foundation

$$
EMA_t=\alpha P_t+(1-\alpha)EMA_{t-1},\quad\alpha=2/(n+1)
$$

## Worked example
For n=3, previous EMA 100 and close 110 give 105.

## Interpretation and limitations
Initialization matters; still a lagging indicator.

## QuantLab implementation
`quantlab/features/price_features.py`
