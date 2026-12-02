"""Refresh the company and stock masters from local listing exports."""

import argparse
import csv
import json
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path

import pyarrow as pa
import yaml

from quantlab.config import BASE_DIR

from .company_master import COMPANY_METADATA, resolve_company
from .providers import ADAPTERS
from .providers.base import ListingBatch, read_rows
from .reference_config import MarketConfig, SourceConfig, load_market_config, load_universe_config
from .reference_storage import SCHEMAS, publish_masters, read_master, reference_lock
from .stock_master import ListingIndex, merge_listing, normalize_listing, validate_masters


@dataclass
class SourceReport:
    market: str
    exchange: str
    source: str
    file: str
    published_at: str | None = None
    inserted: int = 0
    updated: int = 0
    unchanged: int = 0
    unresolved: int = 0
    filtered: int = 0
    duplicates: int = 0
    metadata_gaps: dict[str, int] = field(default_factory=dict)
    error: str | None = None


@dataclass
class ReferenceReport:
    universe: str
    total_requested: int
    companies: int = 0
    listings: int = 0
    sources: list[SourceReport] = field(default_factory=list)

    @property
    def failed(self) -> bool:
        """Whether any enabled source failed to refresh."""
        return any(source.error is not None for source in self.sources)


def _read_crosswalk(path: Path | None) -> dict[tuple[str, str], str]:
    if path is None:
        return {}
    rows, _ = read_rows(path, ",", {"exchange_mic", "ticker", "issuer_key"})
    result = {}
    for row in rows:
        key = (row["exchange_mic"].upper(), row["ticker"].upper())
        issuer = row["issuer_key"]
        if not all(key) or not all(issuer.partition(":")):
            raise ValueError("Invalid issuer crosswalk row")
        if result.setdefault(key, issuer) != issuer:
            raise ValueError(f"Conflicting issuer crosswalk rows for {key}")
    return result


def _merge_batch(
    batch: ListingBatch,
    companies: dict[str, dict],
    stocks: dict[str, dict],
    config: MarketConfig,
    source: SourceConfig,
    report: SourceReport,
    crosswalk: dict[tuple[str, str], str],
    now: datetime,
) -> tuple[dict[str, dict], dict[str, dict]]:
    """Apply a batch to isolated copies until all identities have been checked."""
    if not batch.listings:
        raise ValueError("Source contains no eligible listings")
    companies, stocks = companies.copy(), stocks.copy()
    index = ListingIndex(stocks.values())
    seen: dict[str, tuple] = {}
    issuer_metadata: dict[str, dict] = {}
    for listing in batch.listings:
        incoming = normalize_listing(listing, report.market, config, source.exchange, source.adapter)
        previous = index.resolve(incoming, stocks)
        issuer = crosswalk.get((incoming["exchange_mic"], incoming["ticker"]))
        if issuer and listing.issuer_key and issuer != listing.issuer_key:
            raise ValueError(f"Conflicting issuer crosswalk for {incoming['ticker']}")
        issuer = issuer or listing.issuer_key
        if issuer:
            metadata = issuer_metadata.setdefault(issuer, {})
            for key, value in listing.company.items():
                if value is not None and metadata.setdefault(key, value) != value:
                    raise ValueError(f"Conflicting metadata for {issuer}: {key}")
        signature = (incoming, issuer, listing.company)
        if previous and previous["stock_id"] in seen:
            if seen[previous["stock_id"]] != signature:
                raise ValueError(f"Conflicting duplicate listing: {incoming['ticker']}")
            report.duplicates += 1
            continue
        company_id = resolve_company(
            companies, issuer, listing.company, source.adapter, now,
            previous["company_id"] if previous else None,
        )
        record = merge_listing(incoming, previous, company_id, now)
        if record["trading_currency"] is None:
            record["trading_currency"] = config.currency
        index.add(record)
        stocks[record["stock_id"]] = record
        seen[record["stock_id"]] = signature
        report.unresolved += company_id is None
        if previous is None:
            report.inserted += 1
        elif record != previous:
            report.updated += 1
        else:
            report.unchanged += 1
    for stock_id in seen:
        record = stocks[stock_id]
        for field_name in ("isin", "provider_symbol", "listing_date", "security_name"):
            if record[field_name] is None:
                report.metadata_gaps[field_name] = report.metadata_gaps.get(field_name, 0) + 1
    for issuer in issuer_metadata:
        for field_name in COMPANY_METADATA:
            if companies[issuer][field_name] is None:
                key = f"company.{field_name}"
                report.metadata_gaps[key] = report.metadata_gaps.get(key, 0) + 1
    return companies, stocks


def run_reference_pipeline(
    input_dir: Path,
    output_dir: Path = BASE_DIR / "data/reference",
    market_config: Path = BASE_DIR / "config/markets.yaml",
    universe_config: Path = BASE_DIR / "config/universe.yaml",
    issuer_crosswalk: Path | None = None,
) -> ReferenceReport:
    """Validate configuration and refresh reference data from enabled sources."""
    config = load_market_config(market_config)
    universe = load_universe_config(universe_config, config)
    crosswalk = _read_crosswalk(issuer_crosswalk)
    result = ReferenceReport(universe.name, universe.total_requested)
    output_dir = Path(output_dir)
    with reference_lock(output_dir):
        now = datetime.now(timezone.utc)
        old_companies = read_master(output_dir, "companies.parquet")
        old_stocks = read_master(output_dir, "stock_master.parquet")
        validate_masters(old_companies, old_stocks, config)
        companies = {row["issuer_key"]: row for row in old_companies}
        stocks = {row["stock_id"]: row for row in old_stocks}
        for market, market_config_entry in config.markets.items():
            if not market_config_entry.enabled:
                continue
            for source in market_config_entry.providers:
                report = SourceReport(market, source.exchange, source.adapter, source.file)
                result.sources.append(report)
                try:
                    adapter = ADAPTERS.get(source.adapter)
                    if adapter is None:
                        raise ValueError(f"Unknown provider adapter: {source.adapter}")
                    batch = adapter(Path(input_dir) / source.file)
                    report.published_at = batch.published_at
                    report.filtered = batch.filtered
                    companies, stocks = _merge_batch(
                        batch, companies, stocks, market_config_entry, source, report, crosswalk, now,
                    )
                except (OSError, ValueError, csv.Error) as exc:
                    report.inserted = report.updated = report.unchanged = report.unresolved = 0
                    report.duplicates = 0
                    report.error = str(exc)
        company_rows, stock_rows = list(companies.values()), list(stocks.values())
        validate_masters(company_rows, stock_rows, config)
        if company_rows != old_companies or stock_rows != old_stocks:
            publish_masters(output_dir, company_rows, stock_rows)
        elif not result.sources and not any((output_dir / name).exists() for name in SCHEMAS):
            publish_masters(output_dir, company_rows, stock_rows)
        result.companies = len(company_rows)
        result.listings = len(stock_rows)
    return result


def main(argv: list[str] | None = None) -> int:
    """Run the local reference refresh and print a machine-readable report."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input-dir", required=True, type=Path)
    parser.add_argument("--output-dir", default=BASE_DIR / "data/reference", type=Path)
    parser.add_argument("--market-config", default=BASE_DIR / "config/markets.yaml", type=Path)
    parser.add_argument("--universe-config", default=BASE_DIR / "config/universe.yaml", type=Path)
    parser.add_argument("--issuer-crosswalk", type=Path)
    args = parser.parse_args(argv)
    try:
        report = run_reference_pipeline(**vars(args))
    except (OSError, ValueError, csv.Error, yaml.YAMLError, pa.ArrowException) as exc:
        parser.exit(1, f"Reference refresh failed: {exc}\n")
    print(json.dumps(asdict(report), indent=2))
    return int(report.failed)


if __name__ == "__main__":
    raise SystemExit(main())
