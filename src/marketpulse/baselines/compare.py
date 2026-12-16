"""Common-row comparison, coverage, and dependence-aware (stationary block bootstrap) intervals."""

from __future__ import annotations

import numpy as np
import polars as pl


def coverage(preds: pl.DataFrame) -> pl.DataFrame:
    """Per partition x model x reason: row counts (reason 'forecast' = a forecast exists)."""
    return (preds.with_columns(pl.col("reason").fill_null("forecast"))
            .group_by("partition", "model", "reason").len().sort("partition", "model", "reason"))


def common_ids(preds: pl.DataFrame, models: list[str], eval_ids: pl.Series) -> pl.Series:
    ok = (preds.filter(pl.col("model").is_in(models) & pl.col("reason").is_null()
                       & pl.col("sample_id").is_in(eval_ids.implode()))
          .group_by("sample_id").agg(n=pl.col("model").n_unique()).filter(pl.col("n") == len(models)))
    return ok["sample_id"].sort()


def stationary_bootstrap_mean(x: np.ndarray, mean_block: float, draws: int, seed: int) -> tuple[float, float]:
    """95% percentile CI of the mean of a date-ordered series (Politis-Romano stationary bootstrap)."""
    n = x.size
    if n < 2:
        return float("nan"), float("nan")
    rng = np.random.default_rng(seed)
    p = 1.0 / mean_block
    means = np.empty(draws)
    for d in range(draws):
        idx = np.empty(n, dtype=np.int64)
        idx[0] = rng.integers(n)
        restart = rng.random(n) < p
        starts = rng.integers(n, size=n)
        for i in range(1, n):
            idx[i] = starts[i] if restart[i] else (idx[i - 1] + 1) % n
        means[d] = x[idx].mean()
    lo, hi = np.percentile(means, [2.5, 97.5])
    return float(lo), float(hi)


def paired_daily_diff(errors: pl.DataFrame, model_a: str, model_b: str, loss_col: str) -> np.ndarray:
    """Per-date mean of (loss_a - loss_b) on common rows, ordered by target session."""
    a = errors.filter(pl.col("model") == model_a).select("sample_id", "target_session", pl.col(loss_col).alias("la"))
    b = errors.filter(pl.col("model") == model_b).select("sample_id", pl.col(loss_col).alias("lb"))
    # sort before aggregating so float summation order is independent of join / hash order
    j = (a.join(b, on="sample_id").sort("target_session", "sample_id")
         .group_by("target_session", maintain_order=True).agg(d=(pl.col("la") - pl.col("lb")).mean()))
    return j.sort("target_session")["d"].to_numpy()
