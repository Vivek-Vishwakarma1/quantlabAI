from datetime import date, datetime, timezone
from pathlib import Path

import pytest

from quantlab.data.reference_config import load_market_config, load_universe_config
from quantlab.data.universe_selection import issuer_keys, load_ecb_rates, select_universe, usd_rate

ROOT = Path(__file__).resolve().parents[1]


def test_ecb_cross_rate_uses_only_recent_available_dates(tmp_path):
    source = tmp_path / "rates.xml"
    source.write_text(
        '<Cube xmlns="http://www.ecb.int/vocabulary/2002-08-01/eurofxref">'
        '<Cube time="2026-11-27"><Cube currency="USD" rate="1.1"/>'
        '<Cube currency="INR" rate="110"/></Cube>'
        '<Cube time="2026-11-30"><Cube currency="USD" rate="1.2"/>'
        '<Cube currency="INR" rate="110"/></Cube></Cube>',
        encoding="utf-8",
    )
    rates = load_ecb_rates(source)
    saturday = date(2026, 11, 28)
    assert usd_rate(rates, "INR", saturday) == (date(2026, 11, 27), 0.01)
    assert usd_rate(rates, "EUR", saturday) == (date(2026, 11, 27), 1.1)
    assert usd_rate(rates, "USD", saturday) == (saturday, 1)
    assert usd_rate(rates, "EUR", date(2026, 12, 9)) is None


def test_selection_enforces_quotas_sector_limit_and_verified_issuer(tmp_path):
    market_config = load_market_config(ROOT / "config/markets.yaml")
    rules = load_universe_config({"universe": {
        "name": "fixture",
        "markets": {"IN": {"large_cap": 3}},
        "screening": {
            "maximum_stocks_per_sector": 1,
            "capitalization": {
                market: {"mid_cap_min": 50, "large_cap_min": 100}
                for market in ("US", "DE", "IN")
            },
        },
    }}, market_config)
    candidates, master = [], []
    for ticker, mic, cap, sector in (
        ("A", "XNSE", 250, "Banks"),
        ("A", "XBOM", 250, "Banks"),
        ("B", "XNSE", 200, " banks "),
        ("C", "XNSE", 150, "Energy"),
        ("D", "XNSE", 140, None),
        ("E", "XNSE", 60, "Tech"),
    ):
        base = {"stock_id": f"{mic}:{ticker}", "market": "IN", "exchange_mic": mic, "ticker": ticker}
        master.append({
            **base, "is_active": True, "isin": "INE002A01018" if ticker == "A" else None,
            "company_id": "verified-a" if ticker == "A" and mic == "XNSE" else None,
            "trading_currency": "INR",
        })
        candidates.append({
            **base, "mapping_verified": True, "error": None, "currency": "INR",
            "market_cap": cap, "sector": sector, "average_daily_traded_value_20": 800_000_000,
            "history_start": date(2016, 11, 27), "history_end": date(2026, 11, 27),
            "observed_at": datetime(2026, 11, 28, tzinfo=timezone.utc),
        })
    links = tmp_path / "issuers.csv"
    links.write_text(
        "exchange_mic,ticker,isin,issuer_key\n"
        "XNSE,A,INE002A01018,reviewed:a\nXBOM,A,INE002A01018,reviewed:a\n",
        encoding="utf-8",
    )
    identities = issuer_keys(master, links)
    assert identities == {"XNSE:A": "company:verified-a", "XBOM:A": "company:verified-a"}
    rates = {date(2026, 11, 27): {"USD": 1.1, "INR": 110}}
    table, report = select_universe(candidates, master, market_config, rules, rates, identities)
    assert sorted(table["ticker"].to_pylist()) == ["A", "C"]
    india = report["IN"]
    assert india["categories"]["large_cap"] == {
        "requested": 3, "eligible": 4, "selected": 2, "shortfall": 1,
    }
    assert india["categories"]["mid_cap"]["selected"] == 0
    assert india["excluded"] == {"duplicate_issuer": 1, "sector_limit": 1, "missing_sector": 1}
    assert select_universe(list(reversed(candidates)), master, market_config, rules, rates, identities)[0].equals(table)

    links.write_text(links.read_text().replace("INE002A01018", "WRONG"), encoding="utf-8")
    with pytest.raises(ValueError, match="Unverified issuer link"):
        issuer_keys(master, links)
