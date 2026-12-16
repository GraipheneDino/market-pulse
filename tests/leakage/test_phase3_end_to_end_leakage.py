"""Adversarial end-to-end leakage tests over the full Phase 3 pipeline.

For a cutoff T (origin session), every FEATURE value for origins <= T must be identical whether the
pipeline sees (a) all data, (b) only data available by cutoff(T), or (c) all data with poisoned
future bars and future-dated articles. Labels are excluded (they are future by definition).
"""

from __future__ import annotations

from datetime import date, timedelta
from pathlib import Path

import polars as pl
import pytest

from marketpulse.core.calendar import cutoff_utc
from marketpulse.datasets import fixtures as fx
from marketpulse.datasets.contracts import Phase3Inputs
from marketpulse.datasets.pipeline import build_all

ORIGINS = [date(2022, 11, 4), date(2022, 12, 14), date(2023, 3, 13)]  # EDT edge, news edge, just after DST


def _features_upto(out: Path, origin: date) -> dict[str, pl.DataFrame]:
    res = {}
    lab = pl.read_parquet(out / "labels" / "samples_labels.parquet").select("sample_id", "forecast_origin_session")
    for p in sorted((out / "features").glob("news_*.parquet")):
        f = pl.read_parquet(p).join(lab, on="sample_id")
        res[p.stem] = f.filter(pl.col("forecast_origin_session") <= origin).drop("forecast_origin_session").sort("sample_id")
    m = pl.read_parquet(out / "features" / "market.parquet")
    res["market"] = m.filter(pl.col("session_date") <= origin).sort("security_id", "session_date")
    return res


@pytest.fixture(scope="module")
def full(tmp_path_factory: pytest.TempPathFactory) -> Path:
    out = tmp_path_factory.mktemp("full")
    build_all(Phase3Inputs.checked(fx.bars(), fx.security_master(), fx.news(), fx.coverage()), out, "leak", "fixture")
    return out


@pytest.mark.parametrize("origin", ORIGINS)
def test_truncated_inputs_give_identical_features(full: Path, origin: date, tmp_path: Path) -> None:
    cut = cutoff_utc(origin)
    bars = fx.bars().filter(pl.col("session_date") <= origin)
    news = fx.news()
    n_avail = news.filter(
        (pl.col("timestamp_class") == "verified_observed_time")
        & (pl.max_horizontal("first_observed_at", "provider_published_at") <= cut)
        | (pl.col("timestamp_class") == "verified_publication_time_proxy") & (pl.col("provider_published_at") <= cut)
        | (pl.col("timestamp_class") == "date_only_lagged") & (pl.col("source_date") < origin)
        | (pl.col("timestamp_class") == "unverified_research_only")
        | pl.col("first_observed_at").is_null() & pl.col("provider_published_at").is_null() & pl.col("source_date").is_null())
    # extend the calendar range so origin's own next session exists in both builds
    stub = fx.bars().filter(pl.col("session_date") > origin).group_by("security_id").agg(pl.all().first()).select(bars.columns)
    stub = stub.with_columns(adjustment_verified=pl.lit(False))  # stub target rows carry no usable data
    build_all(Phase3Inputs.checked(pl.concat([bars, stub]), fx.security_master(), n_avail, fx.coverage()),
              tmp_path, "leak", "fixture-truncated")
    a, b = _features_upto(full, origin), _features_upto(tmp_path, origin)
    for k in a:
        assert a[k].equals(b[k]), f"{k} differs for origin {origin}"


@pytest.mark.parametrize("origin", ORIGINS)
def test_poisoned_future_inputs_cannot_change_past_features(full: Path, origin: date, tmp_path: Path) -> None:
    cut = cutoff_utc(origin)
    bars = fx.bars().with_columns([
        pl.when(pl.col("session_date") > origin).then(pl.col(c) * 9.0).otherwise(pl.col(c)).alias(c)
        for c in ("open_split", "high_split", "low_split", "close_split", "volume")])
    template = fx.news().filter(pl.col("article_id") == "pubt0")
    future = pl.concat([template.with_columns(article_id=pl.lit(f"fut{i}"),
                                              provider_published_at=pl.lit(cut + timedelta(microseconds=1 + i)))
                        for i in range(30)]
                       + [fx.news().filter(pl.col("article_id") == "date_fri").with_columns(
                           article_id=pl.lit("fut_date"), source_date=pl.lit(origin))])  # same-day date-only
    build_all(Phase3Inputs.checked(bars, fx.security_master(), pl.concat([fx.news(), future]), fx.coverage()),
              tmp_path, "leak", "fixture-poisoned")
    a, b = _features_upto(full, origin), _features_upto(tmp_path, origin)
    for k in a:
        assert a[k].equals(b[k]), f"{k} differs for origin {origin}"


def test_every_counted_article_was_available_by_cutoff(full: Path) -> None:
    arts = pl.read_parquet(full / "news" / "articles_assigned.parquet").filter(pl.col("eligibility_status") == "eligible")
    lab = pl.read_parquet(full / "labels" / "samples_labels.parquet").select(
        pl.col("forecast_origin_session").alias("eligible_origin_session"), "forecast_cutoff_at").unique()
    j = arts.join(lab, on="eligible_origin_session", how="inner")
    assert j.height > 0
    assert (j["available_at"] <= j["forecast_cutoff_at"]).all()
    assert arts.filter(pl.col("effective_class") == "unverified_research_only").height == 0
