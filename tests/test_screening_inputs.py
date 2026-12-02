import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq
import pytest

from quantlab.data.screening_inputs import collect_screening_inputs


@pytest.fixture
def inputs(tmp_path):
    sample = tmp_path / "sample.csv"
    sample.write_text(
        "exchange_mic,ticker,yahoo_symbol\nXNAS,SAME,SAME\nXETR,SAME,SAME.DE\nXNSE,SAME,SAME.NS\n",
        encoding="utf-8",
    )
    master = tmp_path / "master.parquet"
    pq.write_table(pa.Table.from_pylist([
        {
            "stock_id": market, "company_id": None, "market": market,
            "exchange_mic": mic, "ticker": "SAME", "trading_currency": currency,
            "is_active": True,
        }
        for market, mic, currency in (
            ("US", "XNAS", "USD"), ("DE", "XETR", "EUR"), ("IN", "XNSE", "INR"),
        )
    ]), master)
    return sample, master


class FixtureQuote:
    def __init__(self, symbol):
        self.symbol = symbol

    def get_info(self):
        exchange, currency = {
            "SAME": ("NMS", "USD"), "SAME.DE": ("GER", "EUR"), "SAME.NS": ("BSE", "INR"),
        }[self.symbol]
        return {
            "symbol": self.symbol, "exchange": exchange, "currency": currency, "quoteType": "EQUITY",
            "marketCap": 500_000, "sector": "Technology", "regularMarketTime": 1_765_000_000,
        }

    def history(self, **kwargs):
        assert kwargs["auto_adjust"] is False
        if self.symbol.endswith(".DE"):
            raise RuntimeError("fixture history unavailable")
        return pd.DataFrame(
            {"Close": [10] * 19 + [30], "Volume": [100] * 20},
            index=pd.bdate_range("2020-01-01", periods=20),
        )


def test_pilot_records_coverage_and_isolates_failures(inputs):
    rows = collect_screening_inputs(*inputs, ticker_factory=FixtureQuote).to_pylist()
    us, de, india = rows
    assert us["stock_id"] == "US" and us["mapping_verified"]
    assert us["market_cap"] == 500_000
    assert us["average_daily_traded_value_20"] == 1100
    assert us["history_sessions"] == 20
    assert us["market_cap_quote_at"] is not None
    assert us["missing_fields"] == []
    assert de["mapping_verified"] and de["sector"] == "Technology"
    assert de["average_daily_traded_value_20"] is None
    assert "fixture history unavailable" in de["error"]
    assert not india["mapping_verified"]
    assert india["market_cap"] is None
    assert "exchange does not match" in india["error"]


def test_unknown_listing_is_rejected_before_provider_calls(inputs):
    sample, master = inputs
    with sample.open("a", encoding="utf-8") as file:
        file.write("XETR,UNKNOWN,UNKNOWN.DE\n")
    with pytest.raises(ValueError, match="No supported active listing"):
        collect_screening_inputs(sample, master, ticker_factory=lambda _: pytest.fail("provider called"))
