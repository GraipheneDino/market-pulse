"""Deterministic SYNTHETIC fixture universe for Phase 3 tests and `mp3.py --fixture`.

Not market data. Every value is generated from a fixed seed. Planted cases (dates are XNYS sessions):

SEC-A  full history 2021-06-01..2023-03-31; ticker AAA -> AAB on 2022-06-01 (stable security_id);
       2:1 split effective 2022-08-15 (split-adjusted series continuous, split_event flag);
       dividend ex 2022-09-15; missing session 2022-10-12; conflicting duplicate 2022-11-02;
       identical duplicate 2022-11-03; zero volume 2022-12-07; high<low 2023-01-10;
       no source timestamps (finalization unverified, like FNSPID).
SEC-B  full history; adjustment-basis break before 2022-07-06 (seam); adjustment unverified 2023-02-01;
       source timestamps = close + 30 min, except 2022-12-01 finalised after the cutoff.
SEC-C  short history from 2022-11-01 (< 252 valid observations -> no event labels).
News   SEC-A: all four classes incl. an article exactly at a cutoff and one 1 microsecond later,
       a date-only Friday article, a date-only article with unvalidated semantics, an 'observed' claim
       without first-observed evidence, a syndicated duplicate, and a future-dated article.
       SEC-B has articles but no coverage interval (coverage_missing).
       SEC-C has coverage and zero articles (zero_eligible). SEC-A has an ingestion failure 2022-10-03..07.
"""

from __future__ import annotations

from datetime import date, datetime, timedelta, timezone

import numpy as np
import polars as pl

from marketpulse.core.calendar import cutoff_utc, session_dates, session_open_close_utc

START, END = date(2021, 6, 1), date(2023, 3, 31)
SNAP = "fixture-synthetic-v1"
UTC = timezone.utc


def _sessions(start: date, end: date) -> list[date]:
    return [d for d in session_dates() if start <= d <= end]


def _walk(n: int, seed: int, base: float = 100.0) -> dict[str, np.ndarray]:
    rng = np.random.default_rng(seed)
    close = base * np.exp(np.cumsum(rng.normal(0, 0.015, n)))
    prev = np.concatenate([[base], close[:-1]])
    open_ = prev * np.exp(rng.normal(0, 0.006, n))
    high = np.maximum(open_, close) * np.exp(np.abs(rng.normal(0, 0.008, n)))
    low = np.minimum(open_, close) * np.exp(-np.abs(rng.normal(0, 0.008, n)))
    vol = np.round(1e6 * np.exp(rng.normal(0, 0.3, n)))
    return {"open_split": open_, "high_split": high, "low_split": low, "close_split": close, "volume": vol}


def _bars_for(sec: str, ticker: str, days: list[date], seed: int) -> pl.DataFrame:
    w = _walk(len(days), seed)
    return pl.DataFrame({
        "security_id": sec, "ticker": ticker, "session_date": days, **w,
        "adjustment_verified": True, "basis_break_before": False, "split_event": False, "dividend_ex": False,
        "source_timestamp": [None] * len(days), "source_snapshot_id": SNAP,
    }, schema_overrides={"source_timestamp": pl.Datetime("us", "UTC")})


def bars() -> pl.DataFrame:
    days = _sessions(START, END)
    a = _bars_for("SEC-A", "AAA", days, 1).with_columns(
        ticker=pl.when(pl.col("session_date") >= date(2022, 6, 1)).then(pl.lit("AAB")).otherwise(pl.lit("AAA")),
        split_event=pl.col("session_date") == date(2022, 8, 15),
        dividend_ex=pl.col("session_date") == date(2022, 9, 15),
        volume=pl.when(pl.col("session_date") == date(2022, 12, 7)).then(0.0).otherwise(pl.col("volume")),
        low_split=pl.when(pl.col("session_date") == date(2023, 1, 10)).then(pl.col("high_split") * 1.05)
        .otherwise(pl.col("low_split")),
    ).filter(pl.col("session_date") != date(2022, 10, 12))
    conflict = a.filter(pl.col("session_date") == date(2022, 11, 2)).with_columns(close_split=pl.col("close_split") * 1.01)
    identical = a.filter(pl.col("session_date") == date(2022, 11, 3))
    b = _bars_for("SEC-B", "BBB", days, 2)
    seam = date(2022, 7, 6)
    b = b.with_columns(
        **{c: pl.when(pl.col("session_date") >= seam).then(pl.col(c) * 0.25).otherwise(pl.col(c))
           for c in ("open_split", "high_split", "low_split", "close_split")},
        basis_break_before=pl.col("session_date") == seam,
        adjustment_verified=pl.col("session_date") != date(2023, 2, 1),
        source_timestamp=pl.col("session_date").map_elements(
            lambda d: session_open_close_utc(d)[1] + (timedelta(hours=5) if d == date(2022, 12, 1) else timedelta(minutes=30)),
            return_dtype=pl.Datetime("us", "UTC")),
    )
    c = _bars_for("SEC-C", "CCC", _sessions(date(2022, 11, 1), END), 3)
    return pl.concat([a, conflict, identical, b, c]).sort("security_id", "session_date")


def security_master() -> pl.DataFrame:
    return pl.DataFrame({
        "security_id": ["SEC-A", "SEC-A", "SEC-B", "SEC-C"],
        "ticker": ["AAA", "AAB", "BBB", "CCC"],
        "valid_from": [date(2000, 1, 1), date(2022, 6, 1), date(2000, 1, 1), date(2022, 11, 1)],
        "valid_to": [date(2022, 5, 31), None, None, None],
    })


def _cut(d: date) -> datetime:
    return cutoff_utc(d)


def news() -> pl.DataFrame:
    rows: list[dict[str, object]] = []

    def add(aid: str, cls: str, sec: str = "SEC-A", pub: datetime | None = None, obs: datetime | None = None,
            obs_src: str | None = None, sdate: date | None = None, validated: bool | None = None,
            url: str | None = None, publisher: str = "pub1") -> None:
        rows.append({"article_id": aid, "source_id": "src1", "security_id": sec, "mapping_confidence": 1.0,
                     "publisher": publisher, "title": f"synthetic headline {aid}",
                     "url": url or f"https://example.test/{aid}", "provider_published_at": pub,
                     "first_observed_at": obs, "first_observed_source": obs_src,
                     "ingested_at": datetime(2026, 12, 16, tzinfo=UTC), "source_date": sdate,
                     "source_date_semantics_validated": validated, "timestamp_class": cls,
                     "source_snapshot_id": SNAP})

    rng = np.random.default_rng(7)
    for i, d in enumerate(_sessions(date(2022, 6, 1), date(2023, 3, 1))[::3]):
        t = session_open_close_utc(d)[1] - timedelta(minutes=int(rng.integers(0, 600)))
        add(f"obs{i}", "verified_observed_time", pub=t - timedelta(minutes=5), obs=t, obs_src="vendor_crawl",
            publisher=f"pub{i % 3}")
        add(f"pubt{i}", "verified_publication_time_proxy", pub=t, publisher=f"pub{i % 2}")
    edge = date(2022, 12, 14)
    add("at_cutoff", "verified_observed_time", pub=_cut(edge) - timedelta(hours=1), obs=_cut(edge), obs_src="own_poller")
    add("after_cutoff_1us", "verified_observed_time", pub=_cut(edge) - timedelta(hours=1),
        obs=_cut(edge) + timedelta(microseconds=1), obs_src="own_poller")
    add("date_fri", "date_only_lagged", sdate=date(2022, 12, 16), validated=True)
    add("date_hol", "date_only_lagged", sdate=date(2022, 12, 25), validated=True)  # Sunday/holiday
    add("date_unvalidated", "date_only_lagged", sdate=date(2022, 12, 16), validated=False)
    add("obs_without_evidence", "verified_observed_time", pub=_cut(edge) - timedelta(hours=3))
    add("unverified1", "unverified_research_only", pub=_cut(edge) - timedelta(hours=2))
    add("synd1", "verified_publication_time_proxy", pub=_cut(date(2022, 12, 15)) - timedelta(hours=4),
        url="https://www.Example.test/story-x/?utm=1")
    add("synd2", "verified_publication_time_proxy", pub=_cut(date(2022, 12, 15)) - timedelta(hours=3),
        url="https://example.test/story-x", publisher="pub9")
    add("future", "verified_publication_time_proxy", pub=datetime(2024, 1, 5, 15, tzinfo=UTC))
    add("b1", "verified_publication_time_proxy", sec="SEC-B", pub=_cut(edge) - timedelta(hours=2))
    return pl.DataFrame(rows, schema_overrides={
        "provider_published_at": pl.Datetime("us", "UTC"), "first_observed_at": pl.Datetime("us", "UTC"),
        "ingested_at": pl.Datetime("us", "UTC"), "source_date": pl.Date, "first_observed_source": pl.Utf8,
        "source_date_semantics_validated": pl.Boolean, "mapping_confidence": pl.Float64})


def coverage() -> pl.DataFrame:
    return pl.DataFrame({
        "source_id": ["src1", "src1", "src1"],
        "security_id": ["SEC-A", "SEC-A", "SEC-C"],
        "start_date": [date(2021, 6, 1), date(2022, 10, 3), date(2022, 11, 1)],
        "end_date": [END, date(2022, 10, 7), END],
        "status": ["covered", "ingestion_failure", "covered"],
        "timestamp_classes": "verified_observed_time,verified_publication_time_proxy,date_only_lagged",
    })
