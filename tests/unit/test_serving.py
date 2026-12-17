"""Phase 8a serving layer: build filter, query clamps (defence in depth), replay isolation, status, units."""

from __future__ import annotations

import math
from datetime import date
from pathlib import Path

import polars as pl
import pytest

from serving_support import FIXTURE_VISIBLE, late_dates

from marketpulse.serving import queries as q
from marketpulse.serving import replay
from marketpulse.serving.status import DEGRADED, UNAVAILABLE, VALID, card_status, log_to_pct, prob_to_pct
from marketpulse.serving.store import BeyondVisible, NotFound, ServingError, ServingStore

DATE_COLS = {"forecasts": "origin", "samples_meta": "forecast_origin_session", "outcomes": "target_session",
             "bars": "session_date", "news": "source_date", "securities": "end_date"}
SECS = ("SEC-A", "SEC-B", "SEC-C")


@pytest.fixture(scope="module")
def store(fixture_store: Path) -> ServingStore:
    return ServingStore(fixture_store)


@pytest.fixture(scope="module")
def leaky(leaky_store: Path) -> ServingStore:
    s = ServingStore(leaky_store)
    assert s.visible_until == FIXTURE_VISIBLE
    # precondition: the data on disk really does extend past the claimed boundary
    assert s.scan("bars").select(pl.col("session_date").max()).collect().item() > FIXTURE_VISIBLE
    assert s.scan("outcomes").select(pl.col("target_session").max()).collect().item() > FIXTURE_VISIBLE
    return s


# ---------- build filter ----------

@pytest.mark.parametrize("table", sorted(DATE_COLS))
def test_build_filter_writes_nothing_after_visible(store: ServingStore, table: str) -> None:
    mx = store.scan(table).select(pl.col(DATE_COLS[table]).max()).collect().item()
    assert mx is not None and mx <= FIXTURE_VISIBLE


def test_manifest_records_boundary_and_lineage(store: ServingStore) -> None:
    m = store.manifest
    assert m["visible_until"] == "2022-12-30" and m["mode"] == "historical_replay"
    assert m["evidence_status"].startswith("SYNTHETIC")
    assert set(m["inputs"]) >= {"phase3_lineage_sha256", "phase4_run_sha256"}
    assert all("rows" in v or "sha256" in v for v in m["tables"].values())


def test_news_store_has_no_body_column(store: ServingStore) -> None:
    cols = set(store.scan("news").collect_schema().names())
    assert not cols & {"body", "article", "text", "content", "summary"}  # D-025


def test_store_rejects_incomplete_directory(tmp_path: Path) -> None:
    with pytest.raises(ServingError):
        ServingStore(tmp_path)


# ---------- status and units ----------

def test_card_status_mapping() -> None:
    ok = {"target_is_early_close": False, "ticker_mapping_status": "effective_dated"}
    assert card_status(0.01, None, ok) == (VALID, [])
    assert card_status(None, "insufficient_history", ok) == (UNAVAILABLE, ["insufficient_history"])
    assert card_status(float("nan"), None, ok)[0] == UNAVAILABLE
    assert card_status(0.01, None, {**ok, "target_is_early_close": True}) == (DEGRADED, ["target_session_early_close"])
    assert card_status(0.01, None, {**ok, "ticker_mapping_status": "static_fallback"})[0] == DEGRADED
    # target-session dividend flags are look-ahead and must not influence status
    assert card_status(0.01, None, {**ok, "dividend_ex": True}) == (VALID, [])


def test_units() -> None:
    assert log_to_pct(math.log(1.05)) == pytest.approx(5.0)
    assert log_to_pct(0.0) == 0.0 and log_to_pct(None) is None and log_to_pct(float("nan")) is None
    assert prob_to_pct(0.125) == 12.5


# ---------- queries ----------

def test_forecast_cards_four_separate_tasks(store: ServingStore) -> None:
    f = q.forecast_cards(store, "SEC-A", date(2022, 12, 1))
    assert [c["task"] for c in f["cards"]] == ["RANGE_CONT", "GAP_CONT", "RANGE_EVENT", "GAP_EVENT"]
    models = {c["task"]: c["model"] for c in f["cards"]}
    assert models == {t: s["primary"] for t, s in store.manifest["models"].items()}
    for c in f["cards"]:
        assert c["model_version"].startswith(c["model"] + "@")
        if c["status"] != UNAVAILABLE:
            assert c["value_display"] is not None


def test_unavailable_card_has_no_number(store: ServingStore) -> None:
    f = q.forecast_cards(store, "SEC-A", date(2021, 6, 1))
    rng = next(c for c in f["cards"] if c["task"] == "RANGE_CONT")
    assert rng["status"] == UNAVAILABLE and rng["value_display"] is None and rng["reasons"] == ["insufficient_history"]


def test_degraded_on_early_close_target(store: ServingStore) -> None:
    f = q.forecast_cards(store, "SEC-A", date(2021, 11, 24))
    assert f["target_session"] == "2021-11-26"
    assert any(c["status"] == DEGRADED and "target_session_early_close" in c["reasons"] for c in f["cards"])


def test_errors(store: ServingStore) -> None:
    with pytest.raises(BeyondVisible):
        q.forecast_cards(store, "SEC-A", date(2023, 1, 3))
    with pytest.raises(NotFound):
        q.forecast_cards(store, "NOPE", date(2022, 12, 1))
    with pytest.raises(NotFound):
        q.forecast_cards(store, "SEC-A", date(2022, 12, 3))  # a Saturday
    with pytest.raises(BeyondVisible):  # origin visible, but its target session is not
        q.outcome(store, "SEC-A", FIXTURE_VISIBLE)


def test_securities_membership(store: ServingStore) -> None:
    ids = {s["security_id"] for s in q.list_securities(store, date(2022, 6, 1))}
    assert ids == set(SECS)
    with pytest.raises(BeyondVisible):
        q.list_securities(store, date(2023, 2, 1))


def test_news_only_eligible_at_origin(store: ServingStore) -> None:
    before = q.news_at(store, "SEC-A", date(2022, 12, 20), 5)
    after = q.news_at(store, "SEC-A", date(2022, 12, 28), 10)
    narrow = q.news_at(store, "SEC-A", date(2022, 12, 28), 5)  # window starts 2022-12-21: the 12-19 article drops out
    assert before["articles"] == 1 and after["articles"] == 2 and narrow["articles"] == 1
    assert narrow["window_start"] == "2022-12-21"
    for n in (before, after, narrow):
        for it in n["items"]:
            assert it["eligible_origin_session"] <= n["origin"] and it["used_in_forecast"] is False
            assert "body" not in it


# ---------- defence in depth: the store holds later rows, the queries must not return them ----------

def test_defence_forecast_and_outcome(leaky: ServingStore) -> None:
    with pytest.raises(BeyondVisible):
        q.forecast_cards(leaky, "SEC-A", date(2023, 2, 1))
    with pytest.raises(BeyondVisible):
        q.risk(leaky, "SEC-A", date(2023, 2, 1))
    with pytest.raises(BeyondVisible):
        q.outcome(leaky, "SEC-A", FIXTURE_VISIBLE)
    with pytest.raises(BeyondVisible):
        q.news_at(leaky, "SEC-A", date(2023, 2, 1), 5)
    with pytest.raises(BeyondVisible):
        replay.inputs_at(leaky, "SEC-A", date(2023, 2, 1), 60, 5)


@pytest.mark.parametrize("sid", SECS)
def test_defence_history_clamps_and_hides_late_outcomes(leaky: ServingStore, sid: str) -> None:
    h = q.history(leaky, sid, date(2021, 1, 1), date(2030, 1, 1), 10_000)
    assert h["end"] == FIXTURE_VISIBLE.isoformat()
    assert max(p["origin"] for p in h["points"]) <= FIXTURE_VISIBLE.isoformat()
    for p in h["points"]:
        if p["target"] > FIXTURE_VISIBLE.isoformat():
            assert p["range_realised_pct"] is None and p["gap_realised_pct"] is None
            assert p["range_event_realised"] is None and p["gap_event_realised"] is None
    assert not late_dates(h, FIXTURE_VISIBLE)


@pytest.mark.parametrize("sid", SECS)
def test_defence_market_clamps(leaky: ServingStore, sid: str) -> None:
    m = q.market(leaky, sid, date(2021, 1, 1), date(2030, 1, 1))
    assert max(b["session_date"] for b in m["bars"]) <= FIXTURE_VISIBLE.isoformat()
    assert not late_dates(m, FIXTURE_VISIBLE)


def test_defence_securities_and_reliability(leaky: ServingStore) -> None:
    secs = q.list_securities(leaky, FIXTURE_VISIBLE)
    assert secs and not late_dates(secs, FIXTURE_VISIBLE)
    r = q.reliability(leaky, "SEC-A", date(2030, 1, 1), 60)
    assert all(t["as_of"] == FIXTURE_VISIBLE.isoformat() for t in r["tasks"])
    assert not late_dates(r, FIXTURE_VISIBLE)


def test_reliability_window_uses_only_targets_up_to_as_of(leaky: ServingStore) -> None:
    a = q.reliability(leaky, "SEC-A", date(2022, 6, 30), 20)
    b = q.reliability(leaky, "SEC-A", date(2022, 12, 30), 20)
    assert a["tasks"][0]["as_of"] == "2022-06-30" and a != b


def test_replay_inputs_contain_nothing_after_origin(leaky: ServingStore) -> None:
    t = date(2022, 12, 20)
    rp = replay.inputs_at(leaky, "SEC-A", t, 60, 5)
    assert max(b["session_date"] for b in rp["bars"]) == t.isoformat()
    assert all(it["eligible_origin_session"] <= t.isoformat() for it in rp["news"]["items"])
    assert "range_realised_pct" not in str(rp) and "y_range" not in str(rp)  # outcome is separate
    assert not late_dates({k: v for k, v in rp.items() if k != "forecast"}, t)
