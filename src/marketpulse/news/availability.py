"""News availability classes and point-in-time eligibility (Phase 3 spec §8.2-8.3).

Each record's CLAIMED class is checked against its evidence and demoted to
`unverified_research_only` (with a reason) when the evidence is missing. Original timestamps are
never modified; `available_at` is a new column.

  verified_observed_time          available_at = max(first_observed_at, provider_published_at)
  verified_publication_time_proxy available_at = provider_published_at
  date_only_lagged                available_at = cutoff(next XNYS session strictly after source_date)
  unverified_research_only        not predictive

Eligible origin = first XNYS origin session with cutoff_utc >= available_at (inclusive boundary).
`ingested_at` is never used as an availability or first-observed time.
"""

from __future__ import annotations

import hashlib

import polars as pl

from marketpulse.audit.dedup import normalize_title, normalize_url

OBSERVED_SOURCES = ("vendor_crawl", "own_poller")
PREDICTIVE = ("verified_observed_time", "verified_publication_time_proxy", "date_only_lagged")
SHORT = {"verified_observed_time": "obs", "verified_publication_time_proxy": "pubt", "date_only_lagged": "dlag"}


def _dup_key(url: str | None, title: str | None) -> str:
    key = normalize_url(url) or ("title:" + normalize_title(title))
    return hashlib.sha1(key.encode()).hexdigest()[:16]


def assign_availability(news: pl.DataFrame, sessions: pl.DataFrame) -> pl.DataFrame:
    claimed = pl.col("timestamp_class")
    df = news.with_columns(
        demotion_reason=pl.when(pl.col("security_id").is_null()).then(pl.lit("unmapped_security"))
        .when((claimed == "verified_observed_time")
              & (pl.col("first_observed_at").is_null() | ~pl.col("first_observed_source").is_in(OBSERVED_SOURCES)
                 | pl.col("first_observed_source").is_null()))
        .then(pl.lit("observed_time_missing_evidence"))
        .when((claimed == "verified_publication_time_proxy") & pl.col("provider_published_at").is_null())
        .then(pl.lit("publication_time_missing"))
        .when((claimed == "date_only_lagged")
              & (pl.col("source_date").is_null() | ~pl.col("source_date_semantics_validated").fill_null(False)))
        .then(pl.lit("date_semantics_unvalidated"))
        .otherwise(None),
    ).with_columns(
        effective_class=pl.when(pl.col("demotion_reason").is_null()).then(claimed)
        .otherwise(pl.lit("unverified_research_only")),
    )
    # date-only: next session strictly after the recorded date
    nxt = sessions.select(pl.col("session_date").alias("_next_session"), pl.col("cutoff_utc").alias("_lag_cutoff"))
    df = df.sort("source_date", nulls_last=True).join_asof(
        nxt.sort("_next_session"), left_on="source_date", right_on="_next_session", strategy="forward",
        allow_exact_matches=False, check_sortedness=False)
    df = df.with_columns(
        available_at=pl.when(pl.col("effective_class") == "verified_observed_time")
        .then(pl.max_horizontal("first_observed_at", "provider_published_at"))
        .when(pl.col("effective_class") == "verified_publication_time_proxy").then(pl.col("provider_published_at"))
        .when(pl.col("effective_class") == "date_only_lagged").then(pl.col("_lag_cutoff"))
        .otherwise(None),
        predictive=pl.col("effective_class").is_in(PREDICTIVE),
        dup_group_id=pl.struct("url", "title").map_elements(lambda s: _dup_key(s["url"], s["title"]),
                                                             return_dtype=pl.Utf8),
    ).drop("_lag_cutoff")
    cut = sessions.select(pl.col("cutoff_utc").alias("_cut"), pl.col("session_date").alias("eligible_origin_session"),
                          pl.col("session_idx").alias("eligible_origin_idx"))
    df = df.sort("available_at", nulls_last=True).join_asof(
        cut.sort("_cut"), left_on="available_at", right_on="_cut", strategy="forward", allow_exact_matches=True,
        check_sortedness=False).drop("_cut")
    df = df.with_columns(
        eligibility_status=pl.when(~pl.col("predictive")).then(pl.lit("not_predictive"))
        .when(pl.col("eligible_origin_session").is_null()).then(pl.lit("after_last_origin_in_range"))
        .otherwise(pl.lit("eligible")))
    return df.sort("article_id")
