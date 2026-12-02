"""Parse the Nasdaq Trader symbol directories."""

from pathlib import Path

from .base import Listing, ListingBatch, read_rows


def _read_directory(path: Path, symbol: str, other: bool) -> ListingBatch:
    required = {symbol, "Security Name", "Test Issue", "ETF"}
    if other:
        required.add("Exchange")
    rows, _ = read_rows(path, "|", required)
    if not rows or not rows[-1][symbol].startswith("File Creation Time:"):
        raise ValueError("Missing Nasdaq directory creation footer")

    records = []
    filtered = 0
    for row in rows[:-1]:
        if any(row[flag] not in {"Y", "N"} for flag in ("Test Issue", "ETF")):
            raise ValueError("Invalid Nasdaq directory flags")
        if (
            row["Test Issue"] == "Y"
            or row["ETF"] == "Y"
            or row.get("NextShares") == "Y"
            or (other and row["Exchange"] != "N")
        ):
            filtered += 1
            continue
        records.append(Listing(
            ticker=row.get("CQS Symbol") or row[symbol],
            instrument_type="equity_candidate",
            provider_symbol=row[symbol],
            security_name=row["Security Name"] or None,
        ))
    return ListingBatch(records, filtered, rows[-1][symbol].split(":", 1)[1].strip())


def read_nasdaq_listed(path: Path) -> ListingBatch:
    """Read securities from the Nasdaq-listed directory."""
    return _read_directory(path, "Symbol", other=False)


def read_nasdaq_other(path: Path) -> ListingBatch:
    """Read NYSE listings from the other-exchange directory."""
    return _read_directory(path, "ACT Symbol", other=True)
