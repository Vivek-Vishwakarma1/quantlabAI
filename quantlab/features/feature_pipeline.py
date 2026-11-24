
from pathlib import Path

import pandas as pd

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
    input_path: Path = RAW_DATA_PATH,
    output_path: Path = PROCESSED_DATA_PATH,
) -> pd.DataFrame:
    """
    Load raw market data, calculate features,
    and save processed data as Parquet.
    """

    input_path = Path(input_path)
    output_path = Path(output_path)

    if not input_path.exists():
        raise FileNotFoundError(
            f"Raw market data not found: {input_path}"
        )

    # 1. Load the raw Parquet dataset
    df = pd.read_parquet(input_path)

    print(f"Loaded {len(df):,} market records")

    # 2. Calculate features
    features_df = calculate_price_features(df)

    # 3. Create output directory
    output_path.parent.mkdir(
        parents=True, exist_ok=True
    )

    # 4. Save processed features
    features_df.to_parquet(
        output_path,
        index=False
    )

    print(f"Saved {len(features_df):,} feature records")
    print(f"Output: {output_path}")

    return features_df


if __name__ == "__main__":
    run_feature_pipeline()
