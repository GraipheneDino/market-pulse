"""Per-security target history available at the forecast origin.

The history of a target series (range or absolute gap) at origin t is the security's sequence of
VALID observed values with session <= t, taken from the Phase 3 market features
(`intraday_log_range`, `abs_overnight_gap`), which are already point-in-time tested.
Invalid sessions are skipped, never zero-filled. Statistics are carried to t as-of the last
valid observation <= t (rule `missing: skip`, configs/baselines/baselines_v1.yaml).
"""

from __future__ import annotations

import math

import polars as pl


def valid_history(feats: pl.DataFrame, value_col: str) -> pl.DataFrame:
    return (feats.select("security_id", "session_date", pl.col(value_col).alias("x"))
            .filter(pl.col("x").is_not_null() & pl.col("x").is_finite())
            .sort("security_id", "session_date"))


def _asof_to_origins(origins: pl.DataFrame, stats: pl.DataFrame) -> pl.DataFrame:
    """Attach per-security stats as of the last valid observation with session <= origin."""
    o = origins.select("sample_id", "security_id", "forecast_origin_session").sort("forecast_origin_session")
    s = stats.rename({"session_date": "forecast_origin_session"}).sort("forecast_origin_session")
    return o.join_asof(s, on="forecast_origin_session", by="security_id", strategy="backward",
                       check_sortedness=False)


def ewma_at_origins(origins: pl.DataFrame, feats: pl.DataFrame, value_col: str, span: int) -> pl.DataFrame:
    """EWMA with alpha = 2/(span+1), s_0 = x_0, recursive; null until `span` valid observations."""
    alpha = 2.0 / (span + 1.0)
    h = valid_history(feats, value_col).with_columns(
        ewma=pl.col("x").ewm_mean(alpha=alpha, adjust=False, min_samples=span).over("security_id"))
    return _asof_to_origins(origins, h.select("security_id", "session_date", "ewma"))


def har_regressors(origins: pl.DataFrame, feats: pl.DataFrame, value_col: str, eps: float) -> pl.DataFrame:
    """z_t, mean(z over last 5 valid obs), mean(z over last 22 valid obs) with z = ln(x + eps).

    z_t is taken only when the ORIGIN session itself has a valid value (no carry-forward of z_t).
    """
    if not (eps > 0 and math.isfinite(eps)):
        raise ValueError("eps must be positive and finite")
    h = valid_history(feats, value_col).with_columns(z=(pl.col("x") + eps).log()).with_columns(
        z_mean_5=pl.col("z").rolling_mean(5, min_samples=5).over("security_id"),
        z_mean_22=pl.col("z").rolling_mean(22, min_samples=22).over("security_id"),
        _obs_session=pl.col("session_date"))
    out = _asof_to_origins(origins, h.select("security_id", "session_date", "z", "z_mean_5", "z_mean_22",
                                             "_obs_session"))
    return out.with_columns(z_t=pl.when(pl.col("_obs_session") == pl.col("forecast_origin_session"))
                            .then(pl.col("z"))).drop("z", "_obs_session")
