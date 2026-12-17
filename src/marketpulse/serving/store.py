"""Open a serving store lazily and enforce its visibility boundary (D-048)."""

from __future__ import annotations

import json
from datetime import date
from functools import lru_cache
from pathlib import Path
from typing import Any

import polars as pl

TABLES = ("forecasts", "samples_meta", "outcomes", "bars", "news", "securities")


class ServingError(Exception):
    pass


class NotFound(ServingError):
    pass


class BeyondVisible(ServingError):
    pass


class ServingStore:
    def __init__(self, path: Path) -> None:
        self.path = Path(path)
        mf = self.path / "manifest.json"
        if not mf.is_file():
            raise ServingError(f"no manifest at {mf}")
        self.manifest: dict[str, Any] = json.loads(mf.read_text(encoding="utf-8"))
        missing = [t for t in TABLES if not (self.path / f"{t}.parquet").is_file()]
        if missing:
            raise ServingError(f"store {self.path.name} missing tables {missing}")
        self.visible_until = date.fromisoformat(self.manifest["visible_until"])

    @classmethod
    def current(cls, root: Path) -> "ServingStore":
        cur = Path(root) / "CURRENT"
        if not cur.is_file():
            raise ServingError(f"no CURRENT pointer in {root}; run scripts/phase8/build_serving_store.py")
        return cls(Path(root) / cur.read_text(encoding="utf-8").strip())

    def scan(self, table: str) -> pl.LazyFrame:
        if table not in TABLES:
            raise ServingError(f"unknown table {table}")
        return pl.scan_parquet(self.path / f"{table}.parquet")

    def check_date(self, d: date) -> None:
        """Every query date must be on or before visible_until (second guard behind the build filter)."""
        if d > self.visible_until:
            raise BeyondVisible(f"{d} is after the visible boundary {self.visible_until} (D-048)")

    def clamp(self, d: date) -> date:
        return min(d, self.visible_until)

    def metrics(self, name: str) -> pl.DataFrame:
        p = self.path / "metrics" / name
        if not p.is_file():
            raise NotFound(f"metrics table {name} not in store")
        return pl.read_csv(p)


@lru_cache(maxsize=4)
def open_store(path: str) -> ServingStore:
    return ServingStore(Path(path))
