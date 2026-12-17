"""Build serving stores from the synthetic Phase 3 / Phase 4 fixture runs (Phase 8a tests)."""

from __future__ import annotations

import json
import re
from datetime import date
from pathlib import Path
from typing import Any

import polars as pl
import yaml

from phase4_support import ROOT, build_phase3_fixture, run

FIXTURE_VISIBLE = date(2022, 12, 30)
# Keys whose dates may legitimately lie after visible_until: calendar facts about a forecast made at origin <= visible.
FORWARD_KEYS = {"target_session", "target", "forecast_cutoff_utc", "cutoff_utc"}
ISO = re.compile(r"^\d{4}-\d{2}-\d{2}")


def membership(security_master: pl.DataFrame) -> pl.DataFrame:
    rows = []
    for i, sid in enumerate(security_master["security_id"].unique().sort()):
        for y in (2021, 2022, 2023):
            rows.append({"security_id": sid, "start_date": date(y, 1, 1), "end_date": date(y, 12, 31), "year": y,
                         "rank": i + 1, "med_dv": 1.0})
    return pl.DataFrame(rows).with_columns(pl.col("year").cast(pl.Int32), pl.col("rank").cast(pl.UInt32))


def build_runs(tmp: Path) -> tuple[Path, Path]:
    p3 = build_phase3_fixture(tmp / "p3")
    p4 = tmp / "p4"
    run(p3, p4)
    return p3, p4


def build_fixture_store(p3: Path, p4: Path, out_root: Path, visible: date, manifest_visible: date | None = None) -> Path:
    """Build a store filtered at `visible`. With manifest_visible set, the manifest claims an EARLIER boundary than
    the data on disk: a deliberately leaky store for the query-layer defence tests."""
    from marketpulse.datasets import fixtures as fx
    from marketpulse.serving.build import build_store

    cfg = yaml.safe_load((ROOT / "configs/dashboard/v1.yaml").read_text(encoding="utf-8"))
    sm = fx.security_master()
    m = build_store(phase3_dir=p3, phase4_dir=p4, bars=fx.bars(), security_master=sm, membership=membership(sm),
                    news=fx.news(), cfg=cfg, out_root=out_root, visible_until=visible,
                    evidence_status="SYNTHETIC - fixture, not evidence", universe_version="fixture-universe")
    path = out_root / m["store_id"]
    if manifest_visible is not None:
        m["visible_until"] = manifest_visible.isoformat()
        (path / "manifest.json").write_text(json.dumps(m, indent=2, default=str), encoding="utf-8")
    return path


def late_dates(obj: Any, visible: date, key: str | None = None) -> list[tuple[str | None, str]]:
    """Every ISO date string after `visible` in a JSON-like object, except calendar keys in FORWARD_KEYS."""
    out: list[tuple[str | None, str]] = []
    if isinstance(obj, dict):
        for k, v in obj.items():
            out += late_dates(v, visible, k)
    elif isinstance(obj, list):
        for v in obj:
            out += late_dates(v, visible, key)
    elif isinstance(obj, str) and ISO.match(obj) and key not in FORWARD_KEYS | {"visible_until", "built_utc"}:
        if date.fromisoformat(obj[:10]) > visible:
            out.append((key, obj))
    return out
