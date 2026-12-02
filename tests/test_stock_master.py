from datetime import date
from pathlib import Path

import pytest
import yaml

from quantlab.data.reference_config import load_market_config, load_universe_config
from quantlab.data.stock_master import validate_masters


ROOT = Path(__file__).resolve().parents[1]


def test_market_and_universe_config():
    raw = yaml.safe_load((ROOT / "config/markets.yaml").read_text(encoding="utf-8"))
    raw["markets"]["DE"]["enabled"] = False
    markets = load_market_config(raw)
    assert markets.base_currency == "EUR"
    assert markets.markets["IN"].exchanges == {"NSE": "XNSE", "BSE": "XBOM"}
    assert markets.markets["US"].timezone == "America/New_York"
    requested = load_universe_config(
        {"universe": {"name": "custom", "markets": {
            "US": {"small_cap": 44, "mid_cap": 0},
            "DE": {"large_cap": 17},
            "IN": {"large_cap": 2},
        }}},
        markets,
    )
    assert requested.total_requested == 46
    assert requested.counts["DE"]["large_cap"] == 17
    assert requested.counts["IN"]["small_cap"] == 0
    assert load_universe_config({"universe": {"name": "empty"}}, markets).total_requested == 0


def test_screening_rules_boundaries_and_history_span():
    markets = load_market_config(ROOT / "config/markets.yaml")
    rules = load_universe_config(ROOT / "config/universe.yaml", markets).screening
    for market, currency in (("US", "USD"), ("DE", "EUR"), ("IN", "INR")):
        bands = rules.capitalization[market]
        assert bands.classify(bands.mid_cap_min - 1, currency) == "small_cap"
        assert bands.classify(bands.mid_cap_min, currency) == "mid_cap"
        assert bands.classify(bands.large_cap_min, currency) == "large_cap"
        assert bands.classify(0, currency) is None
        assert bands.classify(float("nan"), currency) is None
        assert bands.classify(bands.large_cap_min, "JPY") is None
    assert rules.has_minimum_history(date(2019, 2, 28), date(2024, 2, 29))
    assert not rules.has_minimum_history(date(2019, 3, 1), date(2024, 2, 29))
    assert not rules.has_minimum_history(None, date(2024, 2, 29))


def test_invalid_capitalization_order_is_rejected():
    markets = load_market_config(ROOT / "config/markets.yaml")
    raw = yaml.safe_load((ROOT / "config/universe.yaml").read_text(encoding="utf-8"))
    raw["universe"]["screening"]["capitalization"]["DE"]["large_cap_min"] = 1
    with pytest.raises(ValueError, match="DE: capitalization"):
        load_universe_config(raw, markets)


@pytest.mark.parametrize("value", [-1, True, 2.0, "2", None])
def test_invalid_universe_counts(value):
    markets = load_market_config(ROOT / "config/markets.yaml")
    with pytest.raises(ValueError, match="Invalid universe count"):
        load_universe_config(
            {"universe": {"name": "invalid", "markets": {"US": {"large_cap": value}}}},
            markets,
        )


@pytest.mark.parametrize("market, category", [("GB", "large_cap"), ("US", "micro_cap")])
def test_unknown_universe_keys(market, category):
    markets = load_market_config(ROOT / "config/markets.yaml")
    with pytest.raises(ValueError):
        load_universe_config(
            {"universe": {"name": "invalid", "markets": {market: {category: 1}}}},
            markets,
        )


@pytest.mark.parametrize("field, value", [("currency", "ZZZ"), ("timezone", "Mars/Olympus"), ("enabled", "yes")])
def test_invalid_market_metadata(field, value):
    raw = yaml.safe_load((ROOT / "config/markets.yaml").read_text(encoding="utf-8"))
    raw["markets"]["US"][field] = value
    with pytest.raises(ValueError, match="US:"):
        load_market_config(raw)


def test_referential_integrity_and_duplicate_listings():
    markets = load_market_config(ROOT / "config/markets.yaml")
    stock = {
        "stock_id": "listing", "company_id": "missing", "market": "US",
        "exchange": "NASDAQ", "exchange_mic": "XNAS", "ticker": "ABC",
        "trading_currency": "USD", "isin": None, "provider_listing_id": None,
        "identity_aliases": [], "source": "fixture", "instrument_type": "equity",
        "created_at": "now", "updated_at": "now", "is_active": True, "delisting_date": None,
    }
    with pytest.raises(ValueError, match="Unknown company"):
        validate_masters([], [stock], markets)
    stock["company_id"] = None
    with pytest.raises(ValueError, match="Duplicate listing identifier"):
        validate_masters([], [stock, {**stock, "stock_id": "other"}], markets)
