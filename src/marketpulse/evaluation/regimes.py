"""Ex-ante volatility regimes (D-027 as implemented; benchmark-free because D-026 is unresolved).

Regime variable for origin date t: the cross-sectional median, over the universe rows of that
date, of `range_log_mean_20` (each issue's trailing 20-session mean of ln(H/L) at t). Every input
is known at cutoff(t). Tercile cut-points are computed once over TRAIN-partition dates and frozen;
later dates are labelled with the frozen cut-points. Named crises are descriptive slices only.
"""

from __future__ import annotations

from typing import Any

import numpy as np
import polars as pl

REGIME_VAR = "range_log_mean_20"
LABELS = ("low", "mid", "high")


def daily_regime_variable(rows: pl.DataFrame) -> pl.DataFrame:
    """rows: forecast_origin_session, partition, range_log_mean_20 (one row per sample)."""
    return (rows.filter(pl.col(REGIME_VAR).is_not_null())
            .group_by("forecast_origin_session")
            .agg(regime_var=pl.col(REGIME_VAR).median(), partition=pl.col("partition").first(), n=pl.len())
            .sort("forecast_origin_session"))


def freeze_cutpoints(daily: pl.DataFrame, fit_partition: str = "train") -> dict[str, Any]:
    tr = daily.filter(pl.col("partition") == fit_partition)["regime_var"].to_numpy()
    if tr.size < 3:
        raise ValueError("not enough train dates to freeze regime terciles")
    lo, hi = np.quantile(tr, [1 / 3, 2 / 3])
    return {"variable": f"cross-sectional median of {REGIME_VAR} at the origin", "fit_partition": fit_partition,
            "fit_dates": int(tr.size), "q33": float(lo), "q67": float(hi)}


def label_regimes(daily: pl.DataFrame, cut: dict[str, Any]) -> pl.DataFrame:
    v = pl.col("regime_var")
    return daily.with_columns(regime=pl.when(v <= cut["q33"]).then(pl.lit("low"))
                              .when(v <= cut["q67"]).then(pl.lit("mid")).otherwise(pl.lit("high")))
