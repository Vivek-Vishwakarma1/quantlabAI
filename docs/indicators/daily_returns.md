# Daily and cumulative returns

## Concept
Close-to-close percentage change; cumulative returns compound rather than add.

## Mathematical foundation

$$
r_t=P_t/P_{t-1}-1,\quad R_T=\prod_{t=1}^T(1+r_t)-1
$$

## Worked example
100 → 110 → 99 gives +10%, −10%, and −1% cumulative return.

## Interpretation and limitations
Adjusted prices incorporate vendor adjustments; strategy returns instead use equity.

## QuantLab implementation
`quantlab/features/price_features.py`
