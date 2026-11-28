# True Range and ATR

## Concept
True Range captures intraday range and overnight gaps. ATR14 seeds with the mean of 14 TR values, then Wilder smoothing.

## Mathematical foundation

$$
TR_t=\max(H_t-L_t,|H_t-C_{t-1}|,|L_t-C_{t-1}|)\quad ATR_t=(13ATR_{t-1}+TR_t)/14
$$

## Worked example
Previous close 100, high 110, low 106: TR=10. Previous ATR=4 gives new ATR=4.43. At close 108, ATR percentage=4.10%.

## Interpretation and limitations
First TR is high minus low; first 13 ATR values missing per ticker. ATR is not directional or a guaranteed loss bound.

## QuantLab implementation
`quantlab/features/volatility_features.py`
