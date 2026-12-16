"""Target-family dataset views and common-sample manifests (Phase 3 spec §9).

Families: range_continuous, gap_continuous, range_event, gap_event.
Views: market_only (all eligible samples), news_only / market_news per news variant
(verified_observed_time, verified_publication_time_proxy, date_only_lagged) — never merged.
A news view keeps only samples whose widest-window coverage status is observed or zero_eligible.
"""

from __future__ import annotations

import polars as pl

from marketpulse.news.availability import SHORT

ID_COLS = ["sample_id", "security_id", "ticker", "ticker_mapping_status", "forecast_origin_session",
           "forecast_cutoff_at", "cutoff_local", "target_session", "target_session_open_at",
           "target_session_close_at", "target_is_early_close", "origin_bar_availability",
           "target_definition_version", "dataset_version", "source_snapshot_id", "partition"]

FAMILIES: dict[str, dict[str, object]] = {
    "range_continuous": {"labels": ["y_range_log", "y_range_pct"], "key": "y_range_log",
                         "reason": "range_label_reason"},
    "gap_continuous": {"labels": ["y_gap_abs_log", "y_gap_signed_log", "y_gap_pct", "target_dividend_ex",
                                  "target_split_event"], "key": "y_gap_abs_log", "reason": "gap_label_reason"},
    "range_event": {"labels": ["y_range_event", "range_thr", "range_thr_n_obs", "range_thr_window_start",
                               "range_thr_window_end", "threshold_policy", "threshold_method", "threshold_k",
                               "threshold_lookback", "threshold_policy_version"],
                    "key": "y_range_event", "reason": "y_range_event_reason"},
    "gap_event": {"labels": ["y_gap_event", "gap_thr", "gap_thr_n_obs", "gap_thr_window_start", "gap_thr_window_end",
                             "threshold_policy", "threshold_method", "threshold_k", "threshold_lookback",
                             "threshold_policy_version"], "key": "y_gap_event", "reason": "y_gap_event_reason"},
}


def exclusion_reason(family: str) -> pl.Expr:
    f = FAMILIES[family]
    return (pl.when(~pl.col("origin_bar_valid")).then(pl.concat_str([pl.lit("origin_"), pl.col("origin_bar_reason")]))
            .when(pl.col(str(f["key"])).is_null()).then(pl.col(str(f["reason"])).fill_null("label_null"))
            .otherwise(None))


def build_views(base: pl.DataFrame, market_cols: list[str], news: dict[str, pl.DataFrame]
                ) -> tuple[dict[str, pl.DataFrame], pl.DataFrame, pl.DataFrame]:
    """Return ({view_name: frame}, exclusion report, common-sample manifest)."""
    views: dict[str, pl.DataFrame] = {}
    excl_rows = []
    common_rows = []
    for fam, spec in FAMILIES.items():
        labels = [str(c) for c in spec["labels"]]  # type: ignore[union-attr]
        df = base.with_columns(exclusion_reason=exclusion_reason(fam))
        excl_rows.append(df.group_by(pl.col("exclusion_reason").fill_null("eligible")).len()
                         .with_columns(family=pl.lit(fam), view=pl.lit("market_only")))
        elig = df.filter(pl.col("exclusion_reason").is_null())
        views[f"{fam}/market_only"] = elig.select(ID_COLS + labels + ["market_feature_status"] + market_cols)
        for variant, nf in news.items():
            p = SHORT[variant]
            status = f"news_{p}_coverage_status_20"
            nview = elig.join(nf, on="sample_id", how="left")
            reason = pl.when(pl.col(status).is_in(["observed", "zero_eligible"])).then(None).otherwise(
                pl.concat_str([pl.lit("news_"), pl.col(status).fill_null("not_built")]))
            nview = nview.with_columns(news_exclusion_reason=reason)
            excl_rows.append(nview.group_by(pl.col("news_exclusion_reason").fill_null("eligible")
                                            .alias("exclusion_reason")).len()
                             .with_columns(family=pl.lit(fam), view=pl.lit(f"news:{variant}")))
            nview = nview.filter(pl.col("news_exclusion_reason").is_null()).drop("news_exclusion_reason")
            ncols = [c for c in nf.columns if c != "sample_id"]
            views[f"{fam}/news_only/{variant}"] = nview.select(ID_COLS + labels + ncols)
            views[f"{fam}/market_news/{variant}"] = nview.select(ID_COLS + labels + ["market_feature_status"]
                                                                 + market_cols + ncols)
            common_rows.append(nview.select("sample_id").with_columns(family=pl.lit(fam), news_variant=pl.lit(variant)))
    excl = pl.concat(excl_rows, how="diagonal").select("family", "view", "exclusion_reason", "len").sort(
        "family", "view", "exclusion_reason")
    common = (pl.concat(common_rows) if common_rows else
              pl.DataFrame(schema={"sample_id": pl.Utf8, "family": pl.Utf8, "news_variant": pl.Utf8}))
    return views, excl, common.sort("family", "news_variant", "sample_id")
