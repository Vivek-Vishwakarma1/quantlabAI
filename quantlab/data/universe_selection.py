"""Screen a dated candidate snapshot and optionally publish a research universe."""

import argparse
import csv
import hashlib
import json
import math
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path
from xml.etree import ElementTree

import pyarrow as pa
import pyarrow.parquet as pq
import yaml

from quantlab.config import BASE_DIR

from .providers.base import read_rows
from .reference_config import CAP_CATEGORIES, ReferenceConfig, UniverseConfig, load_market_config, load_universe_config
from .screening_inputs import write_snapshot

MAX_FX_AGE_DAYS = 7
MAX_HISTORY_AGE_DAYS = 10
SELECTION_FIELDS = [
    ("stock_id", pa.string()), ("company_id", pa.string()), ("issuer_key", pa.string()),
    ("market", pa.string()), ("exchange_mic", pa.string()), ("ticker", pa.string()),
    ("yahoo_symbol", pa.string()), ("currency", pa.string()), ("sector", pa.string()),
    ("category", pa.string()), ("market_cap", pa.float64()),
    ("average_daily_traded_value_20", pa.float64()), ("liquidity_usd", pa.float64()),
    ("fx_date", pa.date32()), ("usd_per_unit", pa.float64()),
    ("history_start", pa.date32()), ("history_end", pa.date32()),
    ("observed_at", pa.timestamp("us", tz="UTC")),
    ("universe_name", pa.string()), ("rank", pa.int32()),
]


def load_ecb_rates(path: Path) -> dict[date, dict[str, float]]:
    """Read ECB XML rates expressed as currency units per euro."""
    rates = {}
    for node in ElementTree.parse(path).getroot().iter():
        if "time" not in node.attrib:
            continue
        day = date.fromisoformat(node.attrib["time"])
        if day in rates:
            raise ValueError(f"Duplicate ECB rate date: {day}")
        values = {"EUR": 1.0}
        for child in node:
            currency = child.attrib["currency"]
            rate = float(child.attrib["rate"])
            if currency in values or not math.isfinite(rate) or rate <= 0:
                raise ValueError(f"Invalid or duplicate ECB rate for {currency} on {day}")
            values[currency] = rate
        rates[day] = values
    if not rates:
        raise ValueError("ECB XML contains no dated rates")
    return rates


def usd_rate(
    rates: dict[date, dict[str, float]], currency: str, as_of: date,
) -> tuple[date, float] | None:
    """Return a recent USD-per-unit reference rate on or before the final session."""
    if currency == "USD":
        return as_of, 1.0
    days = [
        day for day, quotes in rates.items()
        if 0 <= (as_of - day).days <= MAX_FX_AGE_DAYS and currency in quotes and "USD" in quotes
    ]
    if not days:
        return None
    day = max(days)
    return day, rates[day]["USD"] / rates[day][currency]


def issuer_keys(master: list[dict], path: Path | None) -> dict[str, str]:
    """Check reviewed links against the stock master and join known company identities."""
    keys = {row["stock_id"]: f"company:{row['company_id']}" for row in master if row["company_id"]}
    if path is None:
        return keys
    by_listing = {(row["exchange_mic"], row["ticker"]): row for row in master}
    rows, _ = read_rows(path, ",", {"exchange_mic", "ticker", "isin", "issuer_key"})
    groups: dict[str, set[str]] = defaultdict(set)
    group_by_listing = {}
    for row in rows:
        match = by_listing.get((row["exchange_mic"].upper(), row["ticker"].upper()))
        group = row["issuer_key"]
        if not match or not row["isin"] or match["isin"] != row["isin"].upper() or not group.startswith("reviewed:"):
            raise ValueError(f"Unverified issuer link: {row['exchange_mic']}/{row['ticker']}")
        listing = match["stock_id"]
        if group_by_listing.setdefault(listing, group) != group:
            raise ValueError(f"Conflicting reviewed issuer links for {listing}")
        groups[group].add(listing)
    used_companies = set()
    for group, listings in groups.items():
        known = {keys[listing] for listing in listings if listing in keys}
        if len(known) > 1 or known & used_companies:
            raise ValueError(f"Conflicting company IDs for {group}")
        used_companies.update(known)
        key = next(iter(known), group)
        keys.update(dict.fromkeys(listings, key))
    return keys


def _eligibility(row: dict, rules: UniverseConfig, rates: dict, bands) -> str | None:
    if not row["mapping_verified"] or row["error"]:
        return "provider_unverified_or_failed"
    category = bands.classify(row["market_cap"], row["currency"])
    if category is None:
        return "invalid_cap_or_currency"
    row["category"] = category
    if not row["sector"] or not row["sector"].strip():
        return "missing_sector"
    if not rules.screening.has_minimum_history(row["history_start"], row["history_end"]):
        return "insufficient_history"
    age = (row["observed_at"].date() - row["history_end"]).days
    if not 0 <= age <= MAX_HISTORY_AGE_DAYS:
        return "stale_or_future_history"
    value = row["average_daily_traded_value_20"]
    if value is None or not math.isfinite(value) or value < 0:
        return "missing_liquidity"
    fx = usd_rate(rates, row["currency"], row["history_end"])
    if fx is None:
        return "missing_fx"
    row["fx_date"], row["usd_per_unit"] = fx
    row["liquidity_usd"] = value * row["usd_per_unit"]
    if row["liquidity_usd"] < rules.screening.minimum_daily_dollar_volume_usd:
        return "below_liquidity_floor"
    return None


def select_universe(
    candidates: list[dict], master: list[dict], config: ReferenceConfig,
    rules: UniverseConfig, rates: dict, identities: dict[str, str],
) -> tuple[pa.Table, dict]:
    """Screen current observations and select deterministically within each market."""
    by_id = {row["stock_id"]: row for row in master}
    if len({row["stock_id"] for row in candidates}) != len(candidates):
        raise ValueError("Candidate snapshot contains duplicate stock IDs")
    eligible = defaultdict(list)
    rejected = {key: Counter() for key in config.markets}
    coverage = Counter()
    for candidate in candidates:
        row = candidate.copy()
        market = row["market"]
        if market not in config.markets:
            raise ValueError(f"Unknown candidate market: {market}")
        if not config.markets[market].enabled:
            continue
        reference = by_id.get(row["stock_id"])
        if not reference or not reference["is_active"] or any(
            reference[field] != row[field] for field in ("market", "exchange_mic", "ticker")
        ) or reference["trading_currency"] != row["currency"]:
            rejected[market]["inactive_or_stale_listing"] += 1
            continue
        row["company_id"] = reference["company_id"]
        row["issuer_key"] = identities.get(row["stock_id"])
        coverage[market] += row["issuer_key"] is None
        if not any(rules.counts[market].values()):
            continue
        bands = rules.screening.capitalization.get(market)
        if bands is None:
            raise ValueError(f"Missing capitalization bands: {market}")
        reason = _eligibility(row, rules, rates, bands)
        if reason:
            rejected[market][reason] += 1
        else:
            eligible[market, row["category"]].append(row)

    selected = []
    summary = {}
    used_issuers = set()
    for market, settings in config.markets.items():
        if not settings.enabled:
            continue
        sector_counts = Counter()
        buckets = {}
        for category in CAP_CATEGORIES:
            quota = rules.counts[market][category]
            ranked = sorted(eligible[market, category], key=lambda row: (
                row["market_cap"] if rules.ranking_ascending else -row["market_cap"],
                -row["liquidity_usd"], row["stock_id"],
            ))
            picked = 0
            for row in ranked:
                if picked == quota:
                    break
                issuer, sector = row["issuer_key"], row["sector"].strip().casefold()
                if issuer and issuer in used_issuers:
                    rejected[market]["duplicate_issuer"] += 1
                    continue
                if sector_counts[sector] >= rules.screening.maximum_stocks_per_sector:
                    rejected[market]["sector_limit"] += 1
                    continue
                if issuer:
                    used_issuers.add(issuer)
                sector_counts[sector] += 1
                picked += 1
                selected.append({**row, "universe_name": rules.name, "rank": picked})
            buckets[category] = {
                "requested": quota, "eligible": len(ranked), "selected": picked, "shortfall": quota - picked,
            }
        summary[market] = {
            "categories": buckets, "excluded": dict(rejected[market]),
            "candidates_without_verified_issuer": coverage[market],
        }
    return pa.Table.from_pylist(selected, schema=pa.schema(SELECTION_FIELDS)), summary


def main(argv: list[str] | None = None) -> int:
    """Run a dry run by default or write a new snapshot when requested."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--candidates", type=Path, required=True)
    parser.add_argument("--fx-file", type=Path, required=True)
    parser.add_argument("--stock-master", type=Path, default=BASE_DIR / "data/reference/stock_master.parquet")
    parser.add_argument("--market-config", type=Path, default=BASE_DIR / "config/markets.yaml")
    parser.add_argument("--universe-config", type=Path, default=BASE_DIR / "config/universe.yaml")
    parser.add_argument("--issuer-links", type=Path, default=BASE_DIR / "config/screening_issuer_links.csv")
    parser.add_argument("--output", type=Path, help="New Parquet snapshot path. Omit for a dry run.")
    args = parser.parse_args(argv)
    try:
        config = load_market_config(args.market_config)
        rules = load_universe_config(args.universe_config, config)
        master = pq.read_table(args.stock_master).to_pylist()
        candidates = pq.read_table(args.candidates).to_pylist()
        keys = issuer_keys(master, args.issuer_links)
        rates = load_ecb_rates(args.fx_file)
        table, markets = select_universe(candidates, master, config, rules, rates, keys)
        if args.output:
            sources = {
                key: {"name": path.name, "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}
                for key, path in vars(args).items() if path is not None and key != "output"
            }
            metadata = {"screening_sources": json.dumps(sources), "screening_report": json.dumps(markets)}
            write_snapshot(table.replace_schema_metadata(metadata), args.output)
    except (OSError, ValueError, KeyError, TypeError, csv.Error, yaml.YAMLError, ElementTree.ParseError, pa.ArrowException) as exc:
        parser.exit(1, f"Universe selection failed: {exc}\n")
    print(json.dumps({"selected": table.num_rows, "requested": rules.total_requested, "markets": markets}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
