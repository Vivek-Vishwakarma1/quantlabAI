# MACD

## Concept
Difference between EMA12 and EMA26; signal is EMA9 of MACD.

## Mathematical foundation

$$
M=EMA_{12}-EMA_{26},\quad S=EMA_9(M),\quad H=M-S
$$

## Worked example
EMA12=105, EMA26=100, signal=3: MACD=5, histogram=2.

## Interpretation and limitations
Price-unit dependent; crossover signals can whipsaw. No standalone MACD strategy yet.

## QuantLab implementation
`quantlab/features/price_features.py`
