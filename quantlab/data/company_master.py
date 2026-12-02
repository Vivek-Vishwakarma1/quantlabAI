"""Company master schema and authoritative issuer resolution."""

from datetime import datetime
from uuid import uuid4

import pyarrow as pa

from .reference_config import is_currency

COMPANY_METADATA = ("company_name", "country", "sector", "industry", "reporting_currency", "website")
AUDIT_FIELDS = [
    ("created_at", pa.timestamp("us", tz="UTC")),
    ("updated_at", pa.timestamp("us", tz="UTC")),
]
COMPANY_SCHEMA = pa.schema([
    ("company_id", pa.string()),
    ("issuer_key", pa.string()),
    *((name, pa.string()) for name in COMPANY_METADATA),
    ("source", pa.string()),
    *AUDIT_FIELDS,
])


def resolve_company(
    companies: dict[str, dict],
    issuer_key: str | None,
    metadata: dict[str, str | None],
    source: str,
    now: datetime,
    existing_id: str | None = None,
) -> str | None:
    """Upsert company metadata using an authoritative, namespaced issuer key."""
    reporting_currency = metadata.get("reporting_currency")
    if reporting_currency is not None and not is_currency(reporting_currency):
        raise ValueError(f"Invalid reporting currency: {reporting_currency}")
    if issuer_key is None:
        return existing_id
    namespace, separator, identifier = issuer_key.partition(":")
    if not separator or not namespace.strip() or not identifier.strip():
        raise ValueError("Issuer key must use namespace:identifier")

    previous = companies.get(issuer_key)
    if existing_id and (previous is None or previous["company_id"] != existing_id):
        raise ValueError("Conflicting authoritative company identity")
    record = previous.copy() if previous else {
        "company_id": uuid4().hex,
        "issuer_key": issuer_key,
        "source": source,
        "created_at": now,
        "updated_at": now,
    }
    for field in COMPANY_METADATA:
        if field not in record or (
            metadata.get(field) is not None
            and (record[field] is None or record["source"] == source)
        ):
            record[field] = metadata.get(field)
    if previous != record:
        record["updated_at"] = now
        companies[issuer_key] = record
    return record["company_id"]
