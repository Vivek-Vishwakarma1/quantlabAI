"""Locked, recoverable publication of the two local Parquet masters."""

import os
import shutil
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq

from .company_master import COMPANY_SCHEMA
from .stock_master import STOCK_SCHEMA

SCHEMAS = {"companies.parquet": COMPANY_SCHEMA, "stock_master.parquet": STOCK_SCHEMA}


@contextmanager
def reference_lock(output_dir: Path) -> Iterator[None]:
    """Serialize pipeline writers and recover a pending publication."""
    output_dir.mkdir(parents=True, exist_ok=True)
    with (output_dir / ".reference.lock").open("a+b") as lock:
        if os.name == "nt":
            import msvcrt

            lock.seek(0)
            msvcrt.locking(lock.fileno(), msvcrt.LK_LOCK, 1)
        else:
            import fcntl

            fcntl.flock(lock, fcntl.LOCK_EX)
        # Closing the handle releases the OS lock, including after process exit.
        _recover(output_dir)
        yield


def read_master(output_dir: Path, name: str) -> list[dict]:
    """Read a master and accept the original schema-less empty placeholder."""
    path = output_dir / name
    if not path.exists():
        return []
    table = pq.read_table(path)
    if table.num_rows == 0 and table.num_columns == 0:
        return []
    if not table.schema.equals(SCHEMAS[name]):
        raise ValueError(f"Incompatible existing master schema: {path}")
    return table.to_pylist()


def _replace(source: Path, target: Path) -> None:
    os.replace(source, target)


def _sync(path: Path) -> None:
    with path.open("r+b") as stream:
        os.fsync(stream.fileno())


def _recover(output_dir: Path) -> None:
    work = output_dir / ".reference-transaction"
    if not work.exists():
        return
    pending = work / "pending"
    if pending.exists():
        previous = set(pending.read_text(encoding="ascii").splitlines())
        if not previous <= SCHEMAS.keys():
            raise ValueError("Invalid reference publication journal")
        for name in SCHEMAS:
            target = output_dir / name
            if name in previous:
                staged = work / f"restore-{name}"
                shutil.copyfile(work / f"backup-{name}", staged)
                _sync(staged)
                _replace(staged, target)
            else:
                target.unlink(missing_ok=True)
        pending.unlink()
    for name in SCHEMAS:
        for prefix in ("backup-", "stage-", "restore-"):
            (work / f"{prefix}{name}").unlink(missing_ok=True)
    (work / "pending.tmp").unlink(missing_ok=True)
    work.rmdir()


def publish_masters(output_dir: Path, companies: list[dict], stocks: list[dict]) -> None:
    """Stage both tables and restore the previous pair if publication fails."""
    work = output_dir / ".reference-transaction"
    work.mkdir()
    previous = []
    try:
        for (name, schema), records in zip(SCHEMAS.items(), (companies, stocks)):
            stage = work / f"stage-{name}"
            pq.write_table(pa.Table.from_pylist(records, schema=schema), stage)
            _sync(stage)
            target = output_dir / name
            if target.exists():
                backup = work / f"backup-{name}"
                shutil.copyfile(target, backup)
                _sync(backup)
                previous.append(name)
        marker = work / "pending.tmp"
        marker.write_text("\n".join(previous), encoding="ascii")
        _sync(marker)
        _replace(marker, work / "pending")
        for name in SCHEMAS:
            _replace(work / f"stage-{name}", output_dir / name)
        (work / "pending").unlink()
    finally:
        _recover(output_dir)
