import pandas as pd

from quantlab.backtesting.metrics import (
    compare_with_benchmark,
)

from quantlab.visualization.terminal import (
    display_dataframe,
)


def main():

    df = pd.read_parquet(
        "data/backtests/backtest_metrics.parquet"
    )

    comparison = compare_with_benchmark(df)

    display_dataframe(
        comparison,
        title="QuantLab AI | Strategy vs Benchmark",
    )


if __name__ == "__main__":
    main()