"""Parse Xetra's all-tradable-instruments CSV."""

from pathlib import Path

from .base import Listing, ListingBatch, read_rows


def read_xetra(path: Path) -> ListingBatch:
    """Read equity instruments and retain the file's update label."""
    rows, preamble = read_rows(
        path, ";", {"Mnemonic", "ISIN", "Instrument Type", "MIC Code", "Currency"},
        preamble=True,
    )
    listings = []
    for row in rows:
        if row["Instrument Type"].upper() != "CS":
            continue
        if row["MIC Code"] != "XETR":
            raise ValueError(f"Unexpected Xetra MIC: {row['MIC Code']}")
        listings.append(Listing(
            ticker=row["Mnemonic"],
            provider_symbol=row["Mnemonic"],
            provider_listing_id=row.get("Instrument ID") or None,
            isin=row["ISIN"] or None,
            trading_currency=row["Currency"] or None,
            listing_date=row.get("First Trading Date") or None,
            is_active={"Active": True, "PendingDeletion": False}.get(row.get("Instrument Status")),
            security_name=row.get("Instrument") or None,
        ))
    published = next(
        (row[1] for row in preamble if len(row) > 1 and row[0] == "Date Last Update:"),
        None,
    )
    return ListingBatch(listings, len(rows) - len(listings), published)
