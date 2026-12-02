"""Local listing adapter interface and strict delimited-file reader."""

import csv
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path


@dataclass(frozen=True)
class Listing:
    ticker: str
    instrument_type: str = "equity"
    provider_symbol: str | None = None
    provider_listing_id: str | None = None
    isin: str | None = None
    trading_currency: str | None = None
    listing_date: str | None = None
    delisting_date: str | None = None
    is_active: bool | None = None
    issuer_key: str | None = None
    security_name: str | None = None
    company: dict[str, str | None] = field(default_factory=dict)


@dataclass(frozen=True)
class ListingBatch:
    listings: list[Listing]
    filtered: int = 0
    published_at: str | None = None


Adapter = Callable[[Path], ListingBatch]


def read_rows(
    path: Path,
    delimiter: str,
    required: set[str],
    *,
    preamble: bool = False,
) -> tuple[list[dict[str, str]], list[list[str]]]:
    """Read nonblank rows and reject missing headers or ragged records."""
    with path.open(encoding="utf-8-sig", newline="") as stream:
        rows = [
            [cell.strip() for cell in row]
            for row in csv.reader(stream, delimiter=delimiter, strict=True)
            if any(cell.strip() for cell in row)
        ]
    header_index = next(
        (index for index, row in enumerate(rows) if required <= set(row)),
        None,
    ) if preamble else 0
    if not rows or header_index is None or not required <= set(rows[header_index]):
        raise ValueError(f"Missing columns for {path.name}: {', '.join(sorted(required))}")
    header = rows[header_index]
    names = [name for name in header if name]
    if len(set(names)) != len(names):
        raise ValueError("Duplicate column names")
    body = rows[header_index + 1:]
    if any(len(row) != len(header) for row in body):
        raise ValueError("Inconsistent number of columns")
    return [dict(zip(header, row)) for row in body], rows[:header_index]
