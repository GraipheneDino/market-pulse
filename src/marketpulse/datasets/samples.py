"""Canonical forecasting samples: one row per security per forecast origin.

The origin is a session on which the security has a bar; the target is the NEXT XNYS session
from the exchange calendar (never weekday arithmetic). Samples whose next session lies beyond
the calendar table are not created.
"""

from __future__ import annotations

import hashlib

import polars as pl

LOCAL_CUTOFF = "20:00:00 America/New_York"


def build_samples(bars_prepared: pl.DataFrame, sessions: pl.DataFrame, security_master: pl.DataFrame,
                  target_definition_version: str, dataset_version: str,
                  membership: pl.DataFrame | None = None) -> pl.DataFrame:
    """If `membership` (security_id, start_date, end_date) is given, only origins inside a membership
    interval become samples (D-045). Bars outside membership still feed history elsewhere."""
    out = _build_samples(bars_prepared, sessions, security_master, target_definition_version, dataset_version)
    if membership is None:
        return out
    inside = (out.select("sample_id", "security_id", "forecast_origin_session")
              .join(membership.select("security_id", "start_date", "end_date"), on="security_id", how="inner")
              .filter(pl.col("forecast_origin_session").is_between(pl.col("start_date"), pl.col("end_date")))
              .select("sample_id").unique())
    return out.join(inside, on="sample_id", how="semi").sort("security_id", "forecast_origin_session")


def _build_samples(bars_prepared: pl.DataFrame, sessions: pl.DataFrame, security_master: pl.DataFrame,
                   target_definition_version: str, dataset_version: str) -> pl.DataFrame:
    s = sessions.select(
        pl.col("session_date").alias("forecast_origin_session"),
        pl.col("session_idx").alias("origin_idx"),
        pl.col("cutoff_utc").alias("forecast_cutoff_at"),
        pl.col("next_session").alias("target_session"),
    )
    t = sessions.select(pl.col("session_date").alias("target_session"),
                        pl.col("open_utc").alias("target_session_open_at"),
                        pl.col("close_utc").alias("target_session_close_at"),
                        pl.col("is_early_close").alias("target_is_early_close"))
    o = bars_prepared.filter(pl.col("session_idx").is_not_null()).select(
        "security_id", pl.col("session_date").alias("forecast_origin_session"),
        pl.col("bar_valid").alias("origin_bar_valid"), pl.col("bar_reason").alias("origin_bar_reason"),
        pl.col("ticker_src").alias("origin_ticker_src"), "source_snapshot_id",
        pl.when(pl.col("source_timestamp").is_null()).then(pl.lit("unverified_no_source_timestamp"))
        .otherwise(pl.lit("source_timestamp_present")).alias("origin_bar_availability"),
        "source_timestamp")
    df = o.join(s, on="forecast_origin_session", how="inner").filter(pl.col("target_session").is_not_null())
    df = df.join(t, on="target_session", how="left").with_columns(
        origin_bar_availability=pl.when(
            pl.col("source_timestamp").is_not_null() & (pl.col("source_timestamp") > pl.col("forecast_cutoff_at")))
        .then(pl.lit("finalized_after_cutoff")).otherwise(pl.col("origin_bar_availability")))
    # effective-dated ticker (security master), never the ticker alone as identity; a missing mapping
    # leaves the sample in place with ticker = null and an explicit status (no silent drop)
    sm = security_master.with_columns(pl.col("valid_to").fill_null(pl.date(9999, 12, 31)))
    matched = (df.select("security_id", "forecast_origin_session").join(sm, on="security_id", how="inner")
               .filter((pl.col("forecast_origin_session") >= pl.col("valid_from"))
                       & (pl.col("forecast_origin_session") <= pl.col("valid_to")))
               .group_by("security_id", "forecast_origin_session")
               .agg(ticker=pl.col("ticker").first(), n_matches=pl.len()))
    df = df.join(matched, on=["security_id", "forecast_origin_session"], how="left").with_columns(
        ticker_mapping_status=pl.when(pl.col("n_matches").is_null()).then(pl.lit("no_effective_mapping"))
        .when(pl.col("n_matches") > 1).then(pl.lit("ambiguous_mapping")).otherwise(pl.lit("effective_dated"))
    ).drop("n_matches")
    key = pl.concat_str([pl.col("security_id"), pl.col("forecast_origin_session").cast(pl.Utf8),
                         pl.col("target_session").cast(pl.Utf8), pl.lit(target_definition_version)], separator="|")
    return df.with_columns(
        sample_id=key.map_elements(lambda k: hashlib.sha256(k.encode()).hexdigest()[:20], return_dtype=pl.Utf8),
        cutoff_local=pl.lit(LOCAL_CUTOFF),
        target_definition_version=pl.lit(target_definition_version),
        dataset_version=pl.lit(dataset_version),
    ).drop("source_timestamp").sort("security_id", "forecast_origin_session")
