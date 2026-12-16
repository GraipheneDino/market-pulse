"""Backward-looking market features at the forecast origin (Phase 3 spec §7).

All windows are counted in VALID sessions of the security and end at the origin session t.
min_periods = window: insufficient history -> null (never a shorter window). Returns spanning an
adjustment-basis break are null. No forward fill, no centered windows, no fitted transforms.
"""

from __future__ import annotations

from typing import Any

import polars as pl

STATS = ("mean", "median", "std", "max", "p90")


def _roll(col: str, stat: str, w: int) -> pl.Expr:
    c = pl.col(col)
    expr = {
        "mean": c.rolling_mean(w, min_samples=w),
        "median": c.rolling_median(w, min_samples=w),
        "std": c.rolling_std(w, min_samples=w),
        "max": c.rolling_max(w, min_samples=w),
        "p90": c.rolling_quantile(0.9, interpolation="linear", window_size=w, min_samples=w),
    }[stat]
    return expr.over("security_id").alias(f"{col}_{stat}_{w}")


def market_features(bars_prepared: pl.DataFrame, cfg: dict[str, Any]) -> pl.DataFrame:
    windows = [int(w) for w in cfg["windows_sessions"]]
    horizons = [int(k) for k in cfg["return_horizons"]]
    stats = [s for s in cfg["rolling_statistics"] if s in STATS]
    vol_windows = [int(w) for w in cfg["volume"]["windows_sessions"]]

    allrows = bars_prepared.sort("security_id", "session_date").with_columns(
        epoch=pl.col("basis_break_before").cast(pl.Int32).cum_sum().over("security_id"))
    v = allrows.filter(pl.col("bar_valid")).with_columns(
        n_valid_sessions=pl.int_range(1, pl.len() + 1).over("security_id"),
        log_volume=pl.col("volume").log(),
    )
    feats = [
        *[pl.when(pl.col("epoch").shift(k).over("security_id") == pl.col("epoch"))
          .then((pl.col("close") / pl.col("close").shift(k).over("security_id")).log())
          .alias(f"close_return_{k}") for k in horizons],
        (pl.col("close") / pl.col("open")).log().alias("intraday_return"),
        pl.col("gap_signed_log").alias("signed_overnight_gap"),
        pl.col("gap_abs_log").alias("abs_overnight_gap"),
        pl.col("range_log").alias("intraday_log_range"),
        *[_roll("range_log", s, w) for s in stats for w in windows],
        (pl.col("log_volume") - pl.col("log_volume").shift(1).over("security_id")).alias("volume_change_1"),
        *[pl.col("log_volume").rolling_mean(w, min_samples=w).over("security_id").alias(f"log_volume_mean_{w}")
          for w in vol_windows],
        *[pl.col("log_volume").rolling_std(w, min_samples=w).over("security_id").alias(f"log_volume_std_{w}")
          for w in vol_windows],
        *[(pl.col("volume") / pl.col("volume").rolling_mean(w, min_samples=w).shift(1).over("security_id"))
          .alias(f"volume_ratio_{w}") for w in vol_windows],
        *[((pl.col("log_volume") - pl.col("log_volume").rolling_mean(w, min_samples=w).shift(1).over("security_id"))
           / pl.col("log_volume").rolling_std(w, min_samples=w).shift(1).over("security_id")).alias(f"volume_z_{w}")
          for w in vol_windows],
        pl.col("split_event").alias("origin_split_event"),
        pl.col("dividend_ex").alias("origin_dividend_ex"),
        pl.col("f_high_eq_low").alias("origin_high_eq_low"),
    ]
    out = v.with_columns(feats)
    # gap rolling statistics over gap-valid observations only, carried to valid rows as-of (backward)
    g = (out.filter(pl.col("gap_abs_log").is_not_null()).select("security_id", "session_date", "gap_abs_log")
         .with_columns([_roll("gap_abs_log", s, w) for s in stats for w in windows]).drop("gap_abs_log"))
    if g.height:
        # both sides are explicitly sorted by session_date (hence within every security group)
        out = out.sort("session_date").join_asof(g.sort("session_date"), on="session_date", by="security_id",
                                                 strategy="backward", check_sortedness=False)
    keep = ["security_id", "session_date", "n_valid_sessions", "log_volume"] + [
        c for c in out.columns if c.startswith(("close_return_", "intraday_", "signed_overnight", "abs_overnight",
                                                 "range_log_", "gap_abs_log_", "volume_", "log_volume_", "origin_"))]
    return out.select(list(dict.fromkeys(keep))).sort("security_id", "session_date")


def attach_market_features(samples: pl.DataFrame, feats: pl.DataFrame) -> pl.DataFrame:
    f = feats.rename({"session_date": "forecast_origin_session"})
    out = samples.join(f, on=["security_id", "forecast_origin_session"], how="left")
    return out.with_columns(
        market_feature_status=pl.when(~pl.col("origin_bar_valid")).then(pl.lit("origin_bar_invalid"))
        .when(pl.col("n_valid_sessions").is_null()).then(pl.lit("no_valid_history"))
        .otherwise(pl.lit("observed")))


def feature_columns(feats: pl.DataFrame) -> list[str]:
    return [c for c in feats.columns if c not in ("security_id", "session_date")]
