"""Listing-level stock master and stable identity matching."""

import re
from collections.abc import Iterable
from datetime import date, datetime
from uuid import uuid4

import pyarrow as pa

from .company_master import AUDIT_FIELDS
from .providers.base import Listing
from .reference_config import MarketConfig, ReferenceConfig, is_currency

STOCK_SCHEMA = pa.schema([
    *((name, pa.string()) for name in (
        "stock_id", "company_id", "ticker", "provider_symbol", "market", "exchange",
        "exchange_mic", "isin", "trading_currency", "instrument_type", "source",
        "provider_listing_id", "security_name",
    )),
    ("listing_date", pa.date32()),
    ("delisting_date", pa.date32()),
    ("is_active", pa.bool_()),
    ("identity_aliases", pa.list_(pa.list_(pa.string()))),
    *AUDIT_FIELDS,
])

IdentityKey = tuple[str, ...]


def _keys(record: dict) -> list[IdentityKey]:
    mic = record["exchange_mic"]
    keys = [("ticker", mic, record["ticker"])]
    if record["isin"]:
        keys.append(("isin", mic, record["isin"]))
    if record["provider_listing_id"]:
        keys.append(("provider", mic, record["source"], record["provider_listing_id"]))
    return keys


class ListingIndex:
    """Map current and historical listing identifiers to persistent IDs."""

    def __init__(self, records: Iterable[dict]) -> None:
        self.ids: dict[IdentityKey, str] = {}
        for record in records:
            self.add(record)

    def add(self, record: dict) -> None:
        stock_id = record["stock_id"]
        for key in [*_keys(record), *map(tuple, record["identity_aliases"])]:
            owner = self.ids.setdefault(key, stock_id)
            if owner != stock_id:
                raise ValueError(f"Duplicate listing identifier: {key}")

    def resolve(self, incoming: dict, stocks: dict[str, dict]) -> dict | None:
        ticker_key, *strong_keys = _keys(incoming)
        strong_matches = {self.ids[key] for key in strong_keys if key in self.ids}
        ticker_match = self.ids.get(ticker_key)
        if len(strong_matches) > 1 or strong_matches and ticker_match not in strong_matches | {None}:
            raise ValueError(f"Conflicting listing identifiers for {ticker_key[1:]}")
        stock_id = next(iter(strong_matches), ticker_match)
        if stock_id is None:
            return None
        previous = stocks[stock_id]
        if ticker_match is not None and previous["ticker"] != incoming["ticker"]:
            raise ValueError(f"Ticker matches only a historical alias: {ticker_key[1:]}")
        for field in ("isin", "provider_listing_id"):
            if field == "provider_listing_id" and previous["source"] != incoming["source"]:
                continue
            if previous[field] and incoming[field] and previous[field] != incoming[field]:
                raise ValueError(f"Conflicting {field} for {ticker_key[1:]}")
        if previous["listing_date"] and incoming["listing_date"] and previous["listing_date"] != incoming["listing_date"]:
            raise ValueError(f"Conflicting listing date for {ticker_key[1:]}")
        if (
            not strong_matches
            and not previous["is_active"]
            and (incoming["is_active"] is True or (
                incoming["delisting_date"] is not None
                and previous["delisting_date"] != incoming["delisting_date"]
            ))
        ):
            raise ValueError(f"Possible reuse of an inactive ticker: {ticker_key[1:]}")
        return previous


def normalize_listing(listing: Listing, market: str, config: MarketConfig, exchange: str, source: str) -> dict:
    """Construct a validated listing record without assigning an identity."""
    ticker = listing.ticker.strip().upper()
    currency = listing.trading_currency
    isin = listing.isin.upper() if listing.isin else None
    if not ticker or (currency is not None and not is_currency(currency)):
        raise ValueError(f"Invalid ticker or currency for {exchange}/{ticker}")
    if isin and not re.fullmatch("[A-Z]{2}[A-Z0-9]{9}[0-9]", isin):
        raise ValueError(f"Invalid ISIN format: {isin}")
    listed = date.fromisoformat(listing.listing_date) if listing.listing_date else None
    delisted = date.fromisoformat(listing.delisting_date) if listing.delisting_date else None
    if listed and delisted and listed > delisted:
        raise ValueError(f"Delisting predates listing for {ticker}")
    if delisted and listing.is_active is True:
        raise ValueError(f"Delisted listing cannot be active: {ticker}")
    return {
        "ticker": ticker,
        "provider_symbol": listing.provider_symbol,
        "market": market,
        "exchange": exchange,
        "exchange_mic": config.exchanges[exchange],
        "isin": isin,
        "trading_currency": currency,
        "instrument_type": listing.instrument_type,
        "source": source,
        "provider_listing_id": listing.provider_listing_id,
        "security_name": listing.security_name,
        "listing_date": listed,
        "delisting_date": delisted,
        "is_active": False if delisted else listing.is_active,
    }


def merge_listing(incoming: dict, previous: dict | None, company_id: str | None, now: datetime) -> dict:
    """Preserve existing identity, known metadata, and historical aliases."""
    if previous is None:
        record = {
            **incoming, "stock_id": uuid4().hex, "company_id": company_id,
            "identity_aliases": [], "created_at": now, "updated_at": now,
        }
        if record["is_active"] is None:
            record["is_active"] = True
        return record

    record = previous.copy()
    record.update({key: value for key, value in incoming.items() if value is not None})
    if incoming["source"] != previous["source"]:
        record["provider_listing_id"] = incoming["provider_listing_id"]
    aliases = set(map(tuple, previous["identity_aliases"])) | set(_keys(previous))
    record["identity_aliases"] = [list(key) for key in sorted(aliases - set(_keys(record)))]
    record["company_id"] = company_id
    if record["delisting_date"] and record["is_active"]:
        raise ValueError("A listing with a known delisting date cannot be reactivated")
    listed, delisted = record["listing_date"], record["delisting_date"]
    if listed and delisted and listed > delisted:
        raise ValueError("Delisting predates the recorded listing date")
    if record != previous:
        record["updated_at"] = now
    return record


def validate_masters(companies: list[dict], stocks: list[dict], config: ReferenceConfig) -> None:
    """Validate identifiers, master relationships, and configured exchange mappings."""
    company_ids = {row["company_id"] for row in companies}
    issuer_keys = {row["issuer_key"] for row in companies}
    stock_ids = {row["stock_id"] for row in stocks}
    if (
        None in company_ids or "" in company_ids or len(company_ids) != len(companies)
        or None in issuer_keys or "" in issuer_keys or len(issuer_keys) != len(companies)
        or None in stock_ids or "" in stock_ids or len(stock_ids) != len(stocks)
    ):
        raise ValueError("Missing or duplicate master identifier")
    for row in companies:
        if any(not row[field] for field in ("source", "created_at", "updated_at")):
            raise ValueError(f"Invalid company source or timestamps for {row['company_id']}")
        currency = row["reporting_currency"]
        if currency is not None and not is_currency(currency):
            raise ValueError(f"Invalid reporting currency: {currency}")
    for row in stocks:
        market = config.markets.get(row["market"])
        if market is None or row["exchange"] not in market.exchanges or (
            market.exchanges[row["exchange"]] != row["exchange_mic"]
        ):
            raise ValueError(f"Invalid market or exchange for {row['stock_id']}")
        if not row["ticker"] or not is_currency(row["trading_currency"]):
            raise ValueError(f"Invalid listing fields for {row['stock_id']}")
        if row["company_id"] is not None and row["company_id"] not in company_ids:
            raise ValueError(f"Unknown company for {row['stock_id']}")
        if (
            type(row["is_active"]) is not bool or row["identity_aliases"] is None
            or not row["instrument_type"] or not row["source"]
            or (row["delisting_date"] and row["is_active"])
            or (
                row.get("listing_date") and row["delisting_date"]
                and row["listing_date"] > row["delisting_date"]
            )
            or any(not row[field] for field in ("created_at", "updated_at", "exchange_mic"))
        ):
            raise ValueError(f"Invalid listing status, source or timestamps for {row['stock_id']}")
    ListingIndex(stocks)
