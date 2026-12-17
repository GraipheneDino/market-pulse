"""Session-window news activity features per availability class (no sentiment: D-023 not approved).

Window w for origin t covers eligible origins (t-w, t] in XNYS session index, i.e. articles that
became available in (cutoff(t-w), cutoff(t)]. Coverage status per sample and window:
  ingestion_failure  any failure interval overlaps the window's calendar days
  coverage_missing   no 'covered' interval spans the window's calendar days
  zero_eligible      covered, zero eligible articles
  observed           covered, >= 1 eligible article
Features are NULL (not 0) unless status is observed or zero_eligible.
"""

from __future__ import annotations

import polars as pl

from marketpulse.news.availability import SHORT


def _coverage_status(samples: pl.DataFrame, coverage: pl.DataFrame, sessions: pl.DataFrame, w: int) -> pl.DataFrame:
    idx = sessions.select(pl.col("session_idx"), pl.col("session_date").alias("_wprev"))
    s = samples.select("sample_id", "security_id", "origin_idx", "forecast_origin_session").with_columns(
        _start_idx=pl.col("origin_idx") - w).join(idx, left_on="_start_idx", right_on="session_idx", how="left")
    s = s.with_columns(win_start=(pl.col("_wprev") + pl.duration(days=1)), win_end=pl.col("forecast_origin_session"))
    j = s.join(coverage, on="security_id", how="left")
    agg = j.group_by("sample_id").agg(
        failure=((pl.col("status") == "ingestion_failure") & (pl.col("start_date") <= pl.col("win_end"))
                 & (pl.col("end_date") >= pl.col("win_start"))).any(),
        covered=((pl.col("status") == "covered") & (pl.col("start_date") <= pl.col("win_start"))
                 & (pl.col("end_date") >= pl.col("win_end"))).any(),
        no_start=pl.col("win_start").is_null().any(),
    )
    return agg.select("sample_id", pl.when(pl.col("failure")).then(pl.lit("ingestion_failure"))
                      .when(~pl.col("covered") | pl.col("no_start")).then(pl.lit("coverage_missing"))
                      .otherwise(pl.lit("covered")).alias(f"_cov_{w}"))


def news_features(samples: pl.DataFrame, news_assigned: pl.DataFrame, coverage: pl.DataFrame,
                  sessions: pl.DataFrame, variant: str, windows: list[int]) -> pl.DataFrame:
    """samples need: sample_id, security_id, origin_idx, forecast_origin_session, forecast_cutoff_at."""
    p = SHORT[variant]
    # A source's coverage counts for this variant only if the source can supply this timestamp class.
    # Otherwise "no articles" would be misreported as zero_eligible instead of coverage_missing.
    coverage = coverage.filter(pl.col("timestamp_classes").str.split(",").list.contains(variant))
    elig = news_assigned.filter((pl.col("effective_class") == variant) & (pl.col("eligibility_status") == "eligible"))
    out = samples.select("sample_id", "security_id", "origin_idx", "forecast_origin_session", "forecast_cutoff_at")
    # Collapse to one row per (security, eligible origin, duplicate group, publisher) before expanding
    # windows: counts are summed and distinct counts are preserved, with far fewer exploded rows.
    compact = elig.group_by("security_id", "eligible_origin_idx", "dup_group_id", "publisher").agg(
        n=pl.len(), last=pl.col("available_at").max())
    for w in sorted(windows):
        ex = compact.with_columns(origin_idx=pl.int_ranges(pl.col("eligible_origin_idx"),
                                                           pl.col("eligible_origin_idx") + w)).explode("origin_idx")
        agg = ex.group_by("security_id", "origin_idx").agg(
            pl.col("n").sum().alias(f"news_{p}_count_{w}"),
            pl.col("dup_group_id").n_unique().alias(f"news_{p}_dupgroups_{w}"),
            pl.col("publisher").drop_nulls().n_unique().alias(f"news_{p}_publishers_{w}"),
            pl.col("last").max().alias(f"_last_{w}"))
        out = out.join(agg, on=["security_id", "origin_idx"], how="left")
        out = out.join(_coverage_status(samples, coverage, sessions, w), on="sample_id", how="left")
        cov = pl.col(f"_cov_{w}")
        n = pl.col(f"news_{p}_count_{w}").fill_null(0)
        out = out.with_columns(
            pl.when(cov == "covered").then(pl.when(n > 0).then(pl.lit("observed")).otherwise(pl.lit("zero_eligible")))
            .otherwise(cov).alias(f"news_{p}_coverage_status_{w}"))
        ok = pl.col(f"news_{p}_coverage_status_{w}").is_in(["observed", "zero_eligible"])
        out = out.with_columns([pl.when(ok).then(pl.col(c).fill_null(0)).otherwise(None).alias(c)
                                for c in (f"news_{p}_count_{w}", f"news_{p}_dupgroups_{w}", f"news_{p}_publishers_{w}")])
        if w == max(windows):
            out = out.with_columns(
                pl.when(ok & pl.col(f"_last_{w}").is_not_null())
                .then((pl.col("forecast_cutoff_at") - pl.col(f"_last_{w}")).dt.total_seconds() / 3600.0)
                .alias(f"news_{p}_hours_since_last_{w}"))
        out = out.drop(f"_last_{w}", f"_cov_{w}")
    if 1 in windows and 20 in windows:
        c1 = pl.col(f"news_{p}_count_1").cast(pl.Float64)
        base = c1.rolling_mean(20, min_samples=20).shift(1).over("security_id")
        out = out.sort("security_id", "origin_idx").with_columns(
            pl.when(base > 0).then(c1 / base).alias(f"news_{p}_activity_ratio_20"))  # 0 baseline -> null, not inf
    return out.drop("security_id", "origin_idx", "forecast_origin_session", "forecast_cutoff_at").with_columns(
        pl.lit(variant).alias(f"news_{p}_variant"))
