"""Parse NSE equity listings and the documented BSE interchange CSV."""

from datetime import datetime
from pathlib import Path

from .base import Listing, ListingBatch, read_rows


def read_nse(path: Path) -> ListingBatch:
    """Read the normal equity series from the NSE equity export."""
    rows, _ = read_rows(path, ",", {"SYMBOL", "NAME OF COMPANY", "SERIES", "ISIN NUMBER"})
    listings = []
    for row in rows:
        if row["SERIES"] not in {"EQ", "BE", "BZ"}:
            continue
        raw_date = row.get("DATE OF LISTING")
        listing_date = (
            datetime.strptime(raw_date, "%d-%b-%Y").date().isoformat() if raw_date else None
        )
        listings.append(Listing(
            ticker=row["SYMBOL"],
            provider_symbol=row["SYMBOL"],
            isin=row["ISIN NUMBER"] or None,
            listing_date=listing_date,
            security_name=row["NAME OF COMPANY"] or None,
            company={"company_name": row["NAME OF COMPANY"] or None},
        ))
    return ListingBatch(listings, len(rows) - len(listings))


def read_bse(path: Path) -> ListingBatch:
    """Read a BSE equity export prepared in the documented CSV layout."""
    rows, _ = read_rows(path, ",", {"ticker", "instrument_type"})
    listings = []
    for row in rows:
        if row["instrument_type"].lower() not in {"equity", "common_stock", "preferred_stock"}:
            continue
        status = row.get("is_active", "").lower()
        if status not in {"", "true", "false"}:
            raise ValueError(f"Invalid BSE is_active value: {status}")
        listings.append(Listing(
            ticker=row["ticker"],
            provider_symbol=row.get("provider_symbol") or row["ticker"],
            provider_listing_id=row.get("provider_listing_id") or None,
            isin=row.get("isin") or None,
            trading_currency=row.get("trading_currency") or None,
            listing_date=row.get("listing_date") or None,
            delisting_date=row.get("delisting_date") or None,
            is_active=None if not status else status == "true",
            issuer_key=row.get("issuer_key") or None,
            security_name=row.get("security_name") or row.get("company_name") or None,
            company={
                key: row.get(key) or None
                for key in ("company_name", "country", "sector", "industry", "reporting_currency", "website")
            },
        ))
    return ListingBatch(listings, len(rows) - len(listings))
