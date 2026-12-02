"""Collect a small, explicitly mapped sample of current screening inputs."""

import argparse
import csv
import json
import math
import os
from collections.abc import Callable
from datetime import datetime, timezone
from pathlib import Path
from tempfile import TemporaryDirectory

import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq
import yfinance as yf

from quantlab.config import BASE_DIR

from .providers.base import read_rows

YAHOO_EXCHANGES = {
    "XNAS": {"NMS", "NGM", "NCM"},
    "XNYS": {"NYQ"},
    "XETR": {"GER"},
    "XNSE": {"NSI"},
    "XBOM": {"BSE", "BOM"},
}
LIQUIDITY_SESSIONS = 20
DEFAULT_SAMPLE = BASE_DIR / "config/screening_pilot.csv"
DEFAULT_MASTER = BASE_DIR / "data/reference/stock_master.parquet"
SCHEMA = pa.schema([
    *((key, pa.string()) for key in (
        "stock_id", "company_id", "market", "exchange_mic", "ticker", "yahoo_symbol",
        "currency", "sector", "source", "error",
    )),
    ("observed_at", pa.timestamp("us", tz="UTC")),
    ("market_cap_quote_at", pa.timestamp("us", tz="UTC")),
    ("market_cap", pa.float64()),
    ("average_daily_traded_value_20", pa.float64()),
    ("history_start", pa.date32()),
    ("history_end", pa.date32()),
    ("history_sessions", pa.int32()),
    ("mapping_verified", pa.bool_()),
    ("missing_fields", pa.list_(pa.string())),
])


def _verified_quote(info: dict, row: dict) -> None:
    if str(info.get("symbol", "")).upper() != row["yahoo_symbol"]:
        raise ValueError("Provider symbol could not be verified")
    if info.get("exchange") not in YAHOO_EXCHANGES[row["exchange_mic"]]:
        raise ValueError(f"Provider exchange does not match the listing: {info.get('exchange')!r}")
    if info.get("quoteType") != "EQUITY" or info.get("currency") != row["currency"]:
        raise ValueError("Provider instrument type or trading currency does not match")


def _history_metrics(history: pd.DataFrame, observed_at: datetime) -> dict:
    if history.empty:
        return {}
    if not isinstance(history.index, pd.DatetimeIndex) or history.index.hasnans:
        raise ValueError("Provider history contains invalid session dates")
    exchange_today = observed_at.astimezone(history.index.tz or timezone.utc).date()
    history = history.loc[history.index.date < exchange_today].sort_index().copy()
    history.index = history.index.date
    if history.index.has_duplicates:
        raise ValueError("Provider history contains duplicate sessions")
    close = pd.to_numeric(history["Close"], errors="coerce")
    volume = pd.to_numeric(history["Volume"], errors="coerce")
    valid_close = close.map(math.isfinite) & (close > 0)
    if not valid_close.any():
        return {}
    sessions = close[valid_close].index
    traded = (close * volume).where(
        valid_close & volume.map(math.isfinite) & (volume >= 0)
    ).tail(LIQUIDITY_SESSIONS)
    return {
        "history_start": sessions[0],
        "history_end": sessions[-1],
        "history_sessions": len(sessions),
        "average_daily_traded_value_20": (
            float(traded.mean()) if traded.count() == LIQUIDITY_SESSIONS else None
        ),
    }


def collect_screening_inputs(
    sample: Path,
    stock_master: Path,
    ticker_factory: Callable = yf.Ticker,
) -> pa.Table:
    """Return one observation per sample listing, including failed lookups."""
    requested, _ = read_rows(sample, ",", {"exchange_mic", "ticker", "yahoo_symbol"})
    if not requested:
        raise ValueError("The pilot sample is empty")
    columns = ["stock_id", "company_id", "market", "exchange_mic", "ticker", "trading_currency", "is_active"]
    master = pq.read_table(stock_master, columns=columns).to_pylist()
    lookup = {(row["exchange_mic"], row["ticker"]): row for row in master if row["is_active"]}
    selected = []
    seen = set()
    symbols = set()
    for request in requested:
        key = (request["exchange_mic"].upper(), request["ticker"].upper())
        symbol = request["yahoo_symbol"].upper()
        if key in seen or symbol in symbols or not symbol:
            raise ValueError(f"Duplicate listing, duplicate provider symbol, or blank symbol: {key}")
        if key not in lookup or key[0] not in YAHOO_EXCHANGES:
            raise ValueError(f"No supported active listing matches {key}")
        listing = lookup[key]
        seen.add(key)
        symbols.add(symbol)
        selected.append({
            **{name: listing[name] for name in columns[:5]},
            "yahoo_symbol": symbol,
            "currency": listing["trading_currency"],
            "source": "yfinance",
            "mapping_verified": False,
        })

    fields = ("market_cap", "sector", "average_daily_traded_value_20", "history_start", "history_end", "history_sessions")
    for row in selected:
        row["observed_at"] = datetime.now(timezone.utc)
        try:
            provider = ticker_factory(row["yahoo_symbol"])
            info = provider.get_info()
            _verified_quote(info, row)
            row["mapping_verified"] = True
            cap = info.get("marketCap")
            if isinstance(cap, (int, float)) and not isinstance(cap, bool) and math.isfinite(cap) and cap > 0:
                row["market_cap"] = float(cap)
                stamp = info.get("regularMarketTime")
                if type(stamp) is int and stamp > 0:
                    row["market_cap_quote_at"] = datetime.fromtimestamp(stamp, tz=timezone.utc)
            sector = info.get("sector")
            if isinstance(sector, str) and sector.strip():
                row["sector"] = sector.strip()
            history = provider.history(period="10y", interval="1d", auto_adjust=False, actions=False)
            row.update(_history_metrics(history, row["observed_at"]))
        except Exception as exc:
            # A provider failure for one listing must leave the other results usable.
            row["error"] = f"{type(exc).__name__}: {exc}"
        row["missing_fields"] = [field for field in fields if row.get(field) is None]
    return pa.Table.from_pylist(selected, schema=SCHEMA)


def write_snapshot(table: pa.Table, output: Path) -> None:
    """Publish a new Parquet file without replacing an earlier snapshot."""
    if output.suffix.lower() != ".parquet":
        raise ValueError("Output must be a new .parquet file")
    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output.parent) as temp:
        staged = Path(temp) / "snapshot.parquet"
        pq.write_table(table, staged)
        os.link(staged, output)


def main(argv: list[str] | None = None) -> int:
    """Save a new Parquet snapshot and print a per-listing coverage report."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sample", type=Path, default=DEFAULT_SAMPLE)
    parser.add_argument("--stock-master", type=Path, default=DEFAULT_MASTER)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args(argv)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    output = args.output or BASE_DIR / "data/universe" / f"screening_inputs_{stamp}.parquet"
    try:
        if output.suffix.lower() != ".parquet" or output.exists():
            raise ValueError("Output must be a new .parquet file")
        cache = BASE_DIR / "data/external/yfinance-cache"
        cache.mkdir(parents=True, exist_ok=True)
        yf.set_tz_cache_location(str(cache))
        table = collect_screening_inputs(args.sample, args.stock_master)
        write_snapshot(table, output)
    except (OSError, ValueError, csv.Error, pa.ArrowException) as exc:
        parser.exit(1, f"Screening pilot failed: {exc}\n")
    rows = table.select(["market", "exchange_mic", "ticker", "mapping_verified", "missing_fields", "error"]).to_pylist()
    print(json.dumps({"output": str(output), "listings": rows}, indent=2))
    return int(any(row["missing_fields"] or row["error"] for row in rows))


if __name__ == "__main__":
    raise SystemExit(main())
