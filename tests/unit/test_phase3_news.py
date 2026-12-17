"""Phase 3 news availability classes, eligibility boundaries, coverage status and adversarial cases."""

from __future__ import annotations

from datetime import date, datetime, timedelta, timezone

import polars as pl
import pytest

from marketpulse.core.calendar import cutoff_utc, session_table
from marketpulse.datasets import fixtures as fx
from marketpulse.datasets.samples import build_samples
from marketpulse.labels.targets import prepare_bars
from marketpulse.news.availability import assign_availability
from marketpulse.news.features import news_features

WINDOWS = [1, 5, 20]


@pytest.fixture(scope="module")
def ctx() -> dict[str, pl.DataFrame]:
    sessions = session_table(date(2021, 4, 1), date(2024, 3, 1))
    prepared, _ = prepare_bars(fx.bars(), sessions)
    samples = build_samples(prepared, sessions, fx.security_master(), "tdv1", "dsv-test")
    assigned = assign_availability(fx.news(), sessions)
    return {"sessions": sessions, "samples": samples, "news": assigned}


def _art(ctx: dict[str, pl.DataFrame], aid: str) -> dict[str, object]:
    return ctx["news"].filter(pl.col("article_id") == aid).to_dicts()[0]


def test_original_timestamps_preserved(ctx: dict[str, pl.DataFrame]) -> None:
    raw = fx.news().sort("article_id")
    out = ctx["news"].sort("article_id")
    for c in ("provider_published_at", "first_observed_at", "ingested_at", "source_date", "timestamp_class"):
        assert out[c].to_list() == raw[c].to_list(), c


def test_cutoff_boundary_inclusive(ctx: dict[str, pl.DataFrame]) -> None:
    edge = date(2022, 12, 14)
    assert _art(ctx, "at_cutoff")["eligible_origin_session"] == edge
    assert _art(ctx, "after_cutoff_1us")["eligible_origin_session"] == date(2022, 12, 15)


def test_date_only_lag_uses_calendar(ctx: dict[str, pl.DataFrame]) -> None:
    fri = _art(ctx, "date_fri")                      # dated Fri 2022-12-16 -> first eligible Mon 12-19 cutoff
    assert fri["eligible_origin_session"] == date(2022, 12, 19)
    assert fri["available_at"] == cutoff_utc(date(2022, 12, 19))
    hol = _art(ctx, "date_hol")                      # Sun 2022-12-25; Mon 12-26 holiday -> Tue 12-27
    assert hol["eligible_origin_session"] == date(2022, 12, 27)


@pytest.mark.parametrize("aid,reason", [
    ("date_unvalidated", "date_semantics_unvalidated"),
    ("obs_without_evidence", "observed_time_missing_evidence"),
])
def test_claims_without_evidence_demoted(ctx: dict[str, pl.DataFrame], aid: str, reason: str) -> None:
    a = _art(ctx, aid)
    assert a["effective_class"] == "unverified_research_only" and a["demotion_reason"] == reason
    assert a["predictive"] is False and a["available_at"] is None


def test_ingested_at_never_used_as_availability(ctx: dict[str, pl.DataFrame]) -> None:
    n = ctx["news"]
    assert n.filter(pl.col("available_at") == pl.col("ingested_at")).height == 0
    assert _art(ctx, "obs_without_evidence")["first_observed_at"] is None  # not back-filled from ingested_at


def test_observed_class_uses_later_of_published_and_observed(ctx: dict[str, pl.DataFrame]) -> None:
    a = _art(ctx, "obs0")
    assert a["available_at"] == max(a["first_observed_at"], a["provider_published_at"])


def test_syndicated_duplicates_share_group_and_are_kept(ctx: dict[str, pl.DataFrame]) -> None:
    s1, s2 = _art(ctx, "synd1"), _art(ctx, "synd2")
    assert s1["dup_group_id"] == s2["dup_group_id"]
    assert ctx["news"].filter(pl.col("article_id").is_in(["synd1", "synd2"])).height == 2


def test_future_article_beyond_range_not_eligible(ctx: dict[str, pl.DataFrame]) -> None:
    sessions = session_table(date(2021, 4, 1), date(2023, 3, 31))
    a = assign_availability(fx.news(), sessions).filter(pl.col("article_id") == "future").to_dicts()[0]
    assert a["eligibility_status"] == "after_last_origin_in_range"


def _feat(ctx: dict[str, pl.DataFrame], variant: str) -> pl.DataFrame:
    return news_features(ctx["samples"], ctx["news"], fx.coverage(), ctx["sessions"], variant, WINDOWS).join(
        ctx["samples"].select("sample_id", "security_id", "forecast_origin_session"), on="sample_id")


def test_coverage_states_distinguishable(ctx: dict[str, pl.DataFrame]) -> None:
    f = _feat(ctx, "verified_publication_time_proxy")
    st = lambda sec, d: f.filter((pl.col("security_id") == sec) & (pl.col("forecast_origin_session") == d)).to_dicts()[0]  # noqa: E731
    b = st("SEC-B", date(2022, 12, 14))
    assert b["news_pubt_coverage_status_1"] == "coverage_missing" and b["news_pubt_count_1"] is None
    c = st("SEC-C", date(2022, 12, 14))
    assert c["news_pubt_coverage_status_1"] == "zero_eligible" and c["news_pubt_count_1"] == 0
    fail = st("SEC-A", date(2022, 10, 5))
    assert fail["news_pubt_coverage_status_1"] == "ingestion_failure" and fail["news_pubt_count_1"] is None
    assert set(f["news_pubt_coverage_status_20"].unique().to_list()) <= {
        "observed", "zero_eligible", "coverage_missing", "ingestion_failure"}


def test_class_not_supplied_by_any_source_is_coverage_missing_not_zero(ctx: dict[str, pl.DataFrame]) -> None:
    # A source that covers the dates but cannot supply observed-time news must not create false zeros.
    cov = fx.coverage().with_columns(timestamp_classes=pl.lit("date_only_lagged"))
    obs = news_features(ctx["samples"], ctx["news"], cov, ctx["sessions"], "verified_observed_time", WINDOWS)
    assert set(obs["news_obs_coverage_status_20"].unique().to_list()) == {"coverage_missing"}
    assert obs["news_obs_count_20"].null_count() == obs.height
    dl = news_features(ctx["samples"], ctx["news"], cov, ctx["sessions"], "date_only_lagged", WINDOWS)
    assert "zero_eligible" in set(dl["news_dlag_coverage_status_1"].unique().to_list())


def test_counts_window_and_boundary(ctx: dict[str, pl.DataFrame]) -> None:
    f = _feat(ctx, "verified_observed_time")
    r = lambda d: f.filter((pl.col("security_id") == "SEC-A") & (pl.col("forecast_origin_session") == d)).to_dicts()[0]  # noqa: E731
    on_edge = r(date(2022, 12, 14))
    next_day = r(date(2022, 12, 15))
    edge_articles = ctx["news"].filter((pl.col("effective_class") == "verified_observed_time")
                                       & (pl.col("eligible_origin_session") == date(2022, 12, 14))).height
    assert on_edge["news_obs_count_1"] == edge_articles
    assert next_day["news_obs_count_1"] >= 1  # the +1us article lands on the next origin


def test_unverified_never_counted(ctx: dict[str, pl.DataFrame]) -> None:
    # inject 50 unverified articles on one session; no predictive variant changes
    inj = pl.concat([fx.news()] + [fx.news().filter(pl.col("article_id") == "unverified1").with_columns(
        article_id=pl.lit(f"u{i}")) for i in range(50)])
    assigned = assign_availability(inj, ctx["sessions"])
    for v in ("verified_observed_time", "verified_publication_time_proxy", "date_only_lagged"):
        a = news_features(ctx["samples"], ctx["news"], fx.coverage(), ctx["sessions"], v, WINDOWS)
        b = news_features(ctx["samples"], assigned, fx.coverage(), ctx["sessions"], v, WINDOWS)
        assert a.sort("sample_id").equals(b.sort("sample_id")), v


def test_future_dated_article_cannot_enter_origin(ctx: dict[str, pl.DataFrame]) -> None:
    origin = date(2022, 12, 14)
    base = _feat(ctx, "verified_publication_time_proxy").filter(pl.col("forecast_origin_session") <= origin)
    leak = fx.news().filter(pl.col("article_id") == "pubt0").with_columns(
        article_id=pl.lit("leak"), provider_published_at=pl.lit(cutoff_utc(origin) + timedelta(seconds=1)))
    assigned = assign_availability(pl.concat([fx.news(), leak]), ctx["sessions"])
    after = news_features(ctx["samples"], assigned, fx.coverage(), ctx["sessions"],
                          "verified_publication_time_proxy", WINDOWS).join(
        ctx["samples"].select("sample_id", "security_id", "forecast_origin_session"), on="sample_id").filter(
        pl.col("forecast_origin_session") <= origin)
    assert base.sort("sample_id").equals(after.sort("sample_id"))
