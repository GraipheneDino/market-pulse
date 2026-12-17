"""Phase 3 input contract: what Phase 2 must deliver. Validation raises ContractError on schema
violations; data-quality problems (duplicates, invalid OHLC) are NOT raised here — they are
quarantined with reason codes downstream so every exclusion is counted.
"""

from __future__ import annotations

from dataclasses import dataclass

import polars as pl

UTC_DT = pl.Datetime("us", "UTC")

BARS_SCHEMA: dict[str, pl.DataType] = {
    "security_id": pl.Utf8(),
    "ticker": pl.Utf8(),                     # symbol as delivered by the source for that row
    "session_date": pl.Date(),
    "open_split": pl.Float64(),              # split-adjusted, NOT dividend-adjusted (D-006)
    "high_split": pl.Float64(),
    "low_split": pl.Float64(),
    "close_split": pl.Float64(),
    "volume": pl.Float64(),
    "adjustment_verified": pl.Boolean(),     # Phase 2 verified the split basis for this row
    "basis_break_before": pl.Boolean(),      # adjustment basis differs from the previous row (e.g. D-033 seams)
    "split_event": pl.Boolean(),             # a split takes effect at this session's open
    "dividend_ex": pl.Boolean(),             # cash-dividend ex-date
    "source_timestamp": UTC_DT,              # when the source finalised the bar; null if unknown
    "source_snapshot_id": pl.Utf8(),
}

SECURITY_MASTER_SCHEMA: dict[str, pl.DataType] = {
    "security_id": pl.Utf8(),
    "ticker": pl.Utf8(),
    "valid_from": pl.Date(),
    "valid_to": pl.Date(),                   # null = open-ended
}

NEWS_SCHEMA: dict[str, pl.DataType] = {
    "article_id": pl.Utf8(),
    "source_id": pl.Utf8(),
    "security_id": pl.Utf8(),
    "mapping_confidence": pl.Float64(),
    "publisher": pl.Utf8(),
    "title": pl.Utf8(),
    "url": pl.Utf8(),
    "provider_published_at": UTC_DT,
    "first_observed_at": UTC_DT,
    "first_observed_source": pl.Utf8(),      # vendor_crawl | own_poller | null
    "ingested_at": UTC_DT,
    "source_date": pl.Date(),                # date-only sources
    "source_date_semantics_validated": pl.Boolean(),
    "timestamp_class": pl.Utf8(),            # one of NEWS_CLASSES (Phase 1/2 assignment)
    "source_snapshot_id": pl.Utf8(),
}

COVERAGE_SCHEMA: dict[str, pl.DataType] = {
    "source_id": pl.Utf8(),
    "security_id": pl.Utf8(),
    "start_date": pl.Date(),
    "end_date": pl.Date(),
    "status": pl.Utf8(),                     # covered | ingestion_failure
    "timestamp_classes": pl.Utf8(),          # comma-separated classes this source can supply in the interval
}

MEMBERSHIP_SCHEMA: dict[str, pl.DataType] = {   # D-045: research-universe membership intervals
    "security_id": pl.Utf8(),
    "start_date": pl.Date(),
    "end_date": pl.Date(),
}

NEWS_CLASSES = ("verified_observed_time", "verified_publication_time_proxy", "date_only_lagged",
                "unverified_research_only")


class ContractError(ValueError):
    pass


def validate(df: pl.DataFrame, schema: dict[str, pl.DataType], name: str) -> pl.DataFrame:
    missing = [c for c in schema if c not in df.columns]
    if missing:
        raise ContractError(f"{name}: missing columns {missing}")
    wrong = [f"{c}: {df.schema[c]} != {t}" for c, t in schema.items() if df.schema[c] != t]
    if wrong:
        raise ContractError(f"{name}: wrong dtypes {wrong}")
    return df.select(list(schema))  # extra columns are dropped explicitly, never silently used


@dataclass(frozen=True)
class Phase3Inputs:
    bars: pl.DataFrame
    security_master: pl.DataFrame
    news: pl.DataFrame
    coverage: pl.DataFrame
    snapshot_ids: tuple[str, ...]
    membership: pl.DataFrame | None = None

    @classmethod
    def checked(cls, bars: pl.DataFrame, security_master: pl.DataFrame, news: pl.DataFrame,
                coverage: pl.DataFrame, membership: pl.DataFrame | None = None) -> "Phase3Inputs":
        b = validate(bars, BARS_SCHEMA, "bars")
        n = validate(news, NEWS_SCHEMA, "news")
        bad = n.filter(~pl.col("timestamp_class").is_in(list(NEWS_CLASSES)))
        if bad.height:
            raise ContractError(f"news: {bad.height} rows with unknown timestamp_class")
        cov = validate(coverage, COVERAGE_SCHEMA, "coverage")
        if cov.filter(~pl.col("status").is_in(["covered", "ingestion_failure"])).height:
            raise ContractError("coverage: status must be covered|ingestion_failure")
        snaps = tuple(sorted(set(b["source_snapshot_id"].unique().to_list())
                             | set(n["source_snapshot_id"].unique().to_list())))
        mem = validate(membership, MEMBERSHIP_SCHEMA, "membership") if membership is not None else None
        if mem is not None and mem.filter(pl.col("end_date") < pl.col("start_date")).height:
            raise ContractError("membership: end_date before start_date")
        return cls(b, validate(security_master, SECURITY_MASTER_SCHEMA, "security_master"), n, cov, snaps, mem)
