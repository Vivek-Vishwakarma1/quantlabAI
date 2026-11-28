
from pathlib import Path

import pandas as pd

from quantlab.features.volatility_features import (
    calculate_atr,
)

from quantlab.features.price_features import (
    calculate_price_features,
)

PROJECT_ROOT = Path(__file__).resolve().parents[2]

RAW_DATA_PATH = (
    PROJECT_ROOT / "data" / "raw" /
    "us_equities_daily.parquet"
)

PROCESSED_DATA_PATH = (
    PROJECT_ROOT / "data" / "processed" /
    "us_equities_features.parquet"
)



def run_feature_pipeline(
    input_path=RAW_DATA_PATH,
    output_path=PROCESSED_DATA_PATH,
):
    input_path = Path(input_path)
    output_path = Path(output_path)

    if not input_path.exists():
        raise FileNotFoundError(input_path)

    # Step 1: Load market data
    df = pd.read_parquet(input_path)

    print(f"Loaded {len(df):,} market records")

    # Step 2: Calculate existing price features
    features = calculate_price_features(df)

    print("Price features calculated")

    # Step 3: Calculate ATR features
    features = calculate_atr(features, window=14)

    print("ATR features calculated")

    # Step 4: Save processed data
    output_path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    features.to_parquet(
        output_path,
        index=False,
    )

    print(f"Saved {len(features):,} feature records")
    print(f"Output: {output_path}")

    return features

if __name__ == "__main__":
    run_feature_pipeline()