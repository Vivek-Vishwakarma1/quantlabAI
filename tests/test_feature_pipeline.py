
import pandas as pd

from quantlab.features.feature_pipeline import (
    run_feature_pipeline,
)


def test_feature_pipeline_creates_parquet(tmp_path):
    dates = pd.bdate_range(
        "2025-01-01", periods=220, tz="UTC"
    )

    df = pd.DataFrame({
        "date": dates,
        "ticker": ["TEST"] * 220,
        "open": [100 + i for i in range(220)],
        "high": [101 + i for i in range(220)],
        "low": [99 + i for i in range(220)],
        "close": [100 + i for i in range(220)],
        "volume": [1000] * 220,
    })

    input_path = tmp_path / "raw.parquet"
    output_path = tmp_path / "processed" / "features.parquet"

    df.to_parquet(input_path, index=False)

    result = run_feature_pipeline(
        input_path=input_path,
        output_path=output_path,
    )

    assert output_path.exists()
    assert len(result) == 220

    saved = pd.read_parquet(output_path)

    assert len(saved) == 220
    assert "sma_200" in saved.columns
    assert "rsi_14" in saved.columns
    assert "volatility_20" in saved.columns

    # The first 199 SMA200 values should be unavailable.
    assert saved["sma_200"].iloc[:199].isna().all()
    assert pd.notna(saved["sma_200"].iloc[199])
