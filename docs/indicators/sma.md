# Simple moving average

## Concept
Equal-weight average of the last n closes. Windows: 20, 50, 200 sessions.

## Mathematical foundation

$$
SMA_n(t)=\frac{1}{n}\sum_{i=0}^{n-1}P_{t-i}
$$

## Worked example
98, 100, 102 gives SMA3 = 100.

## Interpretation and limitations
Lags price; initial n−1 observations unavailable.

## QuantLab implementation
`quantlab/features/price_features.py`
