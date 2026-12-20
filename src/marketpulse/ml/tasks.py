"""Phase 5/6 task definitions and leakage-safe loading of Phase 3 views.

`load_view(..., reveal_test=False)` is the **label firewall**: every label column of a test-partition
row is replaced by null before any modelling code sees the frame. Only the logged test unlock
(`marketpulse.ml.testlock`) may call it with `reveal_test=True`.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import polars as pl

from marketpulse.datasets.splits import assign_partition

LABEL_COLUMNS = ("y_range_log", "y_range_pct", "y_gap_abs_log", "y_gap_signed_log", "y_gap_pct",
                 "y_range_event", "y_gap_event")
META_COLUMNS = ("sample_id", "security_id", "ticker", "forecast_origin_session", "target_session", "partition",
                "forecast_cutoff_at", "target_session_open_at", "target_is_early_close")


@dataclass(frozen=True)
class Task:
    name: str
    family: str          # Phase 3 dataset family
    label: str
    kind: str            # continuous | event
    series: str          # range | gap
    origin_value: str    # value of the target series at the origin session (market feature)
    stat_prefix: str     # prefix of the trailing statistics of the target series
    threshold: str | None


TASKS: dict[str, Task] = {
    "RANGE_CONT": Task("RANGE_CONT", "range_continuous", "y_range_log", "continuous", "range",
                       "intraday_log_range", "range_log", None),
    "GAP_CONT": Task("GAP_CONT", "gap_continuous", "y_gap_abs_log", "continuous", "gap",
                     "abs_overnight_gap", "gap_abs_log", None),
    "RANGE_EVENT": Task("RANGE_EVENT", "range_event", "y_range_event", "event", "range",
                        "intraday_log_range", "range_log", "range_thr"),
    "GAP_EVENT": Task("GAP_EVENT", "gap_event", "y_gap_event", "event", "gap",
                      "abs_overnight_gap", "gap_abs_log", "gap_thr"),
}
CONT_TASKS = ("RANGE_CONT", "GAP_CONT")
EVENT_TASKS = ("RANGE_EVENT", "GAP_EVENT")


def view_path(build_dir: Path, task: Task, view: str = "market_only", variant: str | None = None) -> Path:
    base = build_dir / "datasets" / task.family
    return base / f"{view}.parquet" if variant is None else base / view / f"{variant}.parquet"


def load_view(build_dir: Path, task: Task, split_cfg: dict[str, Any], reveal_test: bool = False,
              view: str = "market_only", variant: str | None = None) -> pl.DataFrame:
    """Read a Phase 3 view, (re)assign partitions from the split config, and apply the label firewall."""
    df = assign_partition(pl.read_parquet(view_path(build_dir, task, view, variant)), split_cfg)
    if not reveal_test:
        df = firewall(df)
    return df


def firewall(df: pl.DataFrame) -> pl.DataFrame:
    labels = [c for c in LABEL_COLUMNS if c in df.columns]
    return df.with_columns([pl.when(pl.col("partition") == "test").then(None).otherwise(pl.col(c)).alias(c)
                            for c in labels])


def label_array(df: pl.DataFrame, task: Task) -> Any:
    return df[task.label].cast(pl.Float64).to_numpy()
