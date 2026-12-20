"""Design matrices for Phase 5 (market-only) and Phase 6 (news) models.

Every feature is an origin-time quantity:
- Phase 3 market features at the origin session (truncation-tested in Phase 3);
- EWMA-5/20 of the target series, recomputed point-in-time from valid history <= origin
  (`baselines.history.ewma_at_origins`, the C3 recursion);
- event extras: ratios of recent target-series statistics to the origin threshold, and the
  threshold itself (thresholds use the 252 valid observations up to and including the origin).
No label, partition, target-session or identity column may enter a design (`assert_no_target`).
"""

from __future__ import annotations

from typing import Any

import numpy as np
import polars as pl

from marketpulse.baselines.history import ewma_at_origins
from marketpulse.ml.tasks import LABEL_COLUMNS, Task

EWMA_SPANS = (5, 20)
F1_COMMON = ("range_log_mean_5", "range_log_mean_20", "range_log_mean_60",
             "range_log_median_5", "range_log_median_20", "range_log_median_60",
             "gap_abs_log_mean_5", "gap_abs_log_mean_20", "gap_abs_log_mean_60",
             "gap_abs_log_median_5", "gap_abs_log_median_20", "gap_abs_log_median_60",
             "log_volume", "volume_z_20")
FORBIDDEN = set(LABEL_COLUMNS) | {"sample_id", "security_id", "ticker", "partition", "target_session",
                                  "target_session_open_at", "target_session_close_at", "forecast_origin_session"}
CALENDAR = ("cal_target_dow", "cal_target_month", "cal_target_early_close", "cal_hours_cutoff_to_open")


class DesignError(AssertionError):
    pass


def assert_no_target(names: list[str]) -> None:
    bad = [n for n in names if n in FORBIDDEN or n.startswith("y_")]
    if bad:
        raise DesignError(f"forbidden columns in design matrix: {bad}")


def market_columns(feats: pl.DataFrame) -> list[str]:
    return [c for c in feats.columns if c not in ("security_id", "session_date")]


def add_ewma(view: pl.DataFrame, feats: pl.DataFrame, task: Task) -> pl.DataFrame:
    out = view
    for span in EWMA_SPANS:
        e = ewma_at_origins(view, feats, task.origin_value, span).select("sample_id", pl.col("ewma").alias(f"ewma_{span}"))
        out = out.join(e, on="sample_id", how="left")
    return out


def event_extras(task: Task) -> list[tuple[str, str, str | None]]:
    if task.threshold is None:
        return []
    p, thr = ("r", task.threshold) if task.series == "range" else ("g", task.threshold)
    return [(f"{p}_origin_rel", task.origin_value, thr), (f"{p}_mean5_rel", f"{task.stat_prefix}_mean_5", thr),
            (f"{p}_mean20_rel", f"{task.stat_prefix}_mean_20", thr), (f"{p}_ewma5_rel", "ewma_5", thr),
            (thr, thr, None)]


def add_event_extras(view: pl.DataFrame, task: Task) -> pl.DataFrame:
    exprs = []
    for name, num, den in event_extras(task):
        if den is None:
            continue
        e = pl.when(pl.col(den) > 0).then(pl.col(num) / pl.col(den))
        exprs.append(pl.when(e.is_finite()).then(e).alias(name))
    return view.with_columns(exprs) if exprs else view


def add_calendar(view: pl.DataFrame) -> pl.DataFrame:
    """Issue-agnostic calendar features of the target session (configuration B, research plan §6)."""
    return view.with_columns(
        cal_target_dow=pl.col("target_session").dt.weekday().cast(pl.Float64),
        cal_target_month=pl.col("target_session").dt.month().cast(pl.Float64),
        cal_target_early_close=pl.col("target_is_early_close").cast(pl.Float64),
        cal_hours_cutoff_to_open=(pl.col("target_session_open_at") - pl.col("forecast_cutoff_at")).dt.total_seconds() / 3600.0)


def feature_names(task: Task, feature_set: str, market_cols: list[str], extra: list[str] | None = None) -> list[str]:
    ev = [n for n, _, _ in event_extras(task)]
    ew = [f"ewma_{s}" for s in EWMA_SPANS]
    if feature_set == "F1":
        names = [task.origin_value, *F1_COMMON, *ew, *ev]
    elif feature_set == "F2":
        names = [*market_cols, *ew, *ev]
    elif feature_set == "NEWS_ONLY":
        names = list(CALENDAR)
    else:
        raise ValueError(f"unknown feature set {feature_set}")
    names = names + list(extra or [])
    seen: set[str] = set()
    out = [n for n in names if not (n in seen or seen.add(n))]
    assert_no_target(out)
    return out


def matrix(df: pl.DataFrame, names: list[str]) -> np.ndarray:
    """float32 C-contiguous design; booleans become 0/1; non-finite values become NaN."""
    assert_no_target(names)
    cols = []
    for n in names:
        s = df[n]
        if s.dtype == pl.Boolean:
            s = s.cast(pl.Float64)
        a = s.cast(pl.Float64).to_numpy().astype(np.float64)
        a[~np.isfinite(a)] = np.nan
        cols.append(a)
    return np.ascontiguousarray(np.column_stack(cols).astype(np.float32)) if cols else np.empty((df.height, 0), np.float32)


def prepare(view: pl.DataFrame, feats: pl.DataFrame, task: Task) -> pl.DataFrame:
    """View + EWMA + event extras (+ calendar), sorted by sample_id for stable row order."""
    return add_calendar(add_event_extras(add_ewma(view, feats, task), task)).sort("sample_id")


def describe(names: list[str]) -> dict[str, Any]:
    return {"n_features": len(names), "features": names}
