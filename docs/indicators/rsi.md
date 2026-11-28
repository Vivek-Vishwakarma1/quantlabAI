# Relative strength index

## Concept
Smoothed positive and negative price changes over 14 sessions.

## Mathematical foundation

$$
RSI=100-\frac{100}{1+RS},\quad RS=\overline{G}/\overline{L}
$$

## Worked example
Average gain 2 and average loss magnitude 1 give RSI 66.67.

## Interpretation and limitations
70/30 are reference levels, not automatic trades. Our earlier implementation uses exponential Wilder-style smoothing; seed may differ from textbook Wilder. Zero losses require special handling.

## QuantLab implementation
`quantlab/features/price_features.py`
