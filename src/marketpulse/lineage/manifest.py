"""Deterministic lineage: logical content hashes, code version, config hashes."""

from __future__ import annotations

import hashlib
from pathlib import Path

import polars as pl

SRC = Path(__file__).resolve().parents[1]


def logical_hash(df: pl.DataFrame) -> str:
    """SHA-256 of the frame's CSV after a total row sort (independent of physical file layout)."""
    if df.height == 0:
        return hashlib.sha256((",".join(df.columns) + "|empty").encode()).hexdigest()
    sortable = [c for c, t in df.schema.items() if not isinstance(t, (pl.List, pl.Struct, pl.Object))]
    return hashlib.sha256(df.sort(sortable, nulls_last=True).write_csv().encode()).hexdigest()


def code_version() -> str:
    """Hash of every .py file under src/marketpulse (no Git yet, D-001)."""
    h = hashlib.sha256()
    for p in sorted(SRC.rglob("*.py")):
        h.update(p.relative_to(SRC).as_posix().encode())
        h.update(p.read_bytes())
    return h.hexdigest()
