"""Phase 3: samples, target labels and event thresholds on the synthetic fixture universe."""

from __future__ import annotations

import math
import sqlite3
from datetime import date, datetime, timezone

import polars as pl
import pytest

from marketpulse.core.calendar import session_table
from marketpulse.datasets import fixtures as fx
from marketpulse.datasets.samples import build_samples
from marketpulse.labels.targets import attach_labels, prepare_bars
from marketpulse.labels.thresholds import ThresholdPolicy, attach_events, trailing_thresholds

PRIMARY = ThresholdPolicy("p90_order_statistic", "order_statistic", 252, k=227)


@pytest.fixture(scope="module")
def built() -> dict[str, pl.DataFrame]:
    sessions = session_table(fx.START, fx.END)
    prepared, dups = prepare_bars(fx.bars(), sessions)
    samples = build_samples(prepared, sessions, fx.security_master(), "tdv1", "dsv-test")
    labelled = attach_labels(samples, prepared)
    events = attach_events(labelled, prepared, PRIMARY)
    return {"sessions": sessions, "prepared": prepared, "dups": dups, "samples": samples, "events": events}


def _bar(built: dict[str, pl.DataFrame], sec: str, d: date) -> dict[str, object]:
    return built["prepared"].filter((pl.col("security_id") == sec) & (pl.col("session_date") == d)).to_dicts()[0]


def _sample(built: dict[str, pl.DataFrame], sec: str, origin: date) -> dict[str, object]:
    return built["events"].filter((pl.col("security_id") == sec)
                                  & (pl.col("forecast_origin_session") == origin)).to_dicts()[0]


# ---------- samples and session mapping ----------

def test_target_is_next_calendar_session_and_strictly_after(built: dict[str, pl.DataFrame]) -> None:
    s = built["samples"]
    assert (s["target_session"] > s["forecast_origin_session"]).all()
    assert _sample(built, "SEC-A", date(2022, 11, 23))["target_session"] == date(2022, 11, 25)  # Thanksgiving
    assert _sample(built, "SEC-A", date(2022, 11, 23))["target_is_early_close"] is True
    assert _sample(built, "SEC-A", date(2022, 12, 23))["target_session"] == date(2022, 12, 27)  # Christmas obs.
    assert _sample(built, "SEC-A", date(2022, 7, 1))["target_session"] == date(2022, 7, 5)


def test_cutoff_dst(built: dict[str, pl.DataFrame]) -> None:
    assert _sample(built, "SEC-A", date(2022, 11, 4))["forecast_cutoff_at"] == datetime(2022, 11, 5, 0, tzinfo=timezone.utc)
    assert _sample(built, "SEC-A", date(2022, 11, 7))["forecast_cutoff_at"] == datetime(2022, 11, 8, 1, tzinfo=timezone.utc)
    assert _sample(built, "SEC-A", date(2023, 3, 10))["forecast_cutoff_at"] == datetime(2023, 3, 11, 1, tzinfo=timezone.utc)
    assert _sample(built, "SEC-A", date(2023, 3, 13))["forecast_cutoff_at"] == datetime(2023, 3, 14, 0, tzinfo=timezone.utc)


def test_sample_ids_unique_and_deterministic(built: dict[str, pl.DataFrame]) -> None:
    s = built["samples"]
    assert s["sample_id"].n_unique() == s.height
    sessions = built["sessions"]
    again = build_samples(built["prepared"], sessions, fx.security_master(), "tdv1", "dsv-test")
    assert again["sample_id"].to_list() == s["sample_id"].to_list()


def test_ticker_change_keeps_security_identity(built: dict[str, pl.DataFrame]) -> None:
    assert _sample(built, "SEC-A", date(2022, 5, 31))["ticker"] == "AAA"
    assert _sample(built, "SEC-A", date(2022, 6, 1))["ticker"] == "AAB"
    assert _sample(built, "SEC-A", date(2022, 6, 1))["ticker_mapping_status"] == "effective_dated"


def test_origin_bar_availability_status(built: dict[str, pl.DataFrame]) -> None:
    assert _sample(built, "SEC-A", date(2022, 12, 1))["origin_bar_availability"] == "unverified_no_source_timestamp"
    assert _sample(built, "SEC-B", date(2022, 11, 30))["origin_bar_availability"] == "source_timestamp_present"
    assert _sample(built, "SEC-B", date(2022, 12, 1))["origin_bar_availability"] == "finalized_after_cutoff"


# ---------- data integrity ----------

def test_duplicates_identical_collapsed_conflicting_quarantined(built: dict[str, pl.DataFrame]) -> None:
    rep = {r["session_date"]: r["resolution"] for r in built["dups"].to_dicts()}
    assert rep == {date(2022, 11, 2): "quarantined_conflict", date(2022, 11, 3): "collapsed_identical"}
    assert _bar(built, "SEC-A", date(2022, 11, 2))["bar_reason"] == "conflicting_duplicate"
    assert _bar(built, "SEC-A", date(2022, 11, 3))["bar_valid"] is True
    assert built["prepared"].group_by("security_id", "session_date").len()["len"].max() == 1


@pytest.mark.parametrize("sec,d,reason", [
    ("SEC-A", date(2022, 12, 7), "zero_volume"),
    ("SEC-A", date(2023, 1, 10), "ohlc_inconsistent"),
    ("SEC-B", date(2023, 2, 1), "adjustment_unverified"),
])
def test_invalid_bars_reason_coded(built: dict[str, pl.DataFrame], sec: str, d: date, reason: str) -> None:
    b = _bar(built, sec, d)
    assert b["bar_reason"] == reason and b["range_log"] is None and b["gap_abs_log"] is None


def test_missing_session_not_forward_filled(built: dict[str, pl.DataFrame]) -> None:
    assert built["prepared"].filter((pl.col("security_id") == "SEC-A")
                                    & (pl.col("session_date") == date(2022, 10, 12))).height == 0
    s = _sample(built, "SEC-A", date(2022, 10, 11))
    assert s["y_range_log"] is None and s["range_label_reason"] == "target_bar_missing"
    assert _bar(built, "SEC-A", date(2022, 10, 13))["gap_reason"] == "gap_prev_session_missing"


def test_seam_voids_gap_but_not_range(built: dict[str, pl.DataFrame]) -> None:
    b = _bar(built, "SEC-B", date(2022, 7, 6))
    assert b["gap_reason"] == "gap_basis_break" and b["gap_abs_log"] is None and b["range_log"] is not None


def test_split_day_gap_has_no_artificial_jump(built: dict[str, pl.DataFrame]) -> None:
    b = _bar(built, "SEC-A", date(2022, 8, 15))
    assert b["split_event"] is True and b["gap_abs_log"] is not None and b["gap_abs_log"] < 0.1


# ---------- label formulas ----------

def test_label_formulas_and_transforms(built: dict[str, pl.DataFrame]) -> None:
    e = built["events"].filter(pl.col("y_range_log").is_not_null() & pl.col("y_gap_abs_log").is_not_null())
    assert e.height > 500
    for r in e.head(50).to_dicts():
        tb = _bar(built, r["security_id"], r["target_session"])
        assert r["y_range_log"] == pytest.approx(math.log(tb["high"] / tb["low"]), abs=1e-15)
        assert r["y_gap_abs_log"] == abs(r["y_gap_signed_log"])
        assert r["y_range_pct"] == pytest.approx(100 * (math.exp(r["y_range_log"]) - 1), rel=1e-12)
        assert r["y_gap_pct"] == pytest.approx(100 * (math.exp(r["y_gap_abs_log"]) - 1), rel=1e-12)


def _sqlite_reference(raw: pl.DataFrame, sessions: pl.DataFrame) -> dict[tuple[str, date], tuple[float | None, float | None]]:
    """Independent SQL implementation of bar validity, range and signed gap."""
    con = sqlite3.connect(":memory:")
    con.execute("CREATE TABLE bars(sec, d, o REAL, h REAL, l REAL, c REAL, v REAL, av INT, bb INT)")
    con.executemany("INSERT INTO bars VALUES (?,?,?,?,?,?,?,?,?)", [
        (r["security_id"], r["session_date"].isoformat(), r["open_split"], r["high_split"], r["low_split"],
         r["close_split"], r["volume"], int(r["adjustment_verified"]), int(r["basis_break_before"]))
        for r in raw.to_dicts()])
    con.execute("CREATE TABLE cal(d, prev_d)")
    con.executemany("INSERT INTO cal VALUES (?,?)", [(r["session_date"].isoformat(),
                    r["prev_session"].isoformat() if r["prev_session"] else None) for r in sessions.to_dicts()])
    sql = """
    WITH u AS (SELECT DISTINCT * FROM bars),
    k AS (SELECT sec, d, COUNT(*) AS nd, MIN(o) o, MIN(h) h, MIN(l) l, MIN(c) c, MIN(v) v, MIN(av) av, MAX(bb) bb
          FROM u GROUP BY sec, d),
    o AS (SELECT k.*, cal.prev_d, (cal.d IS NOT NULL) AS oncal,
            LAG(k.d) OVER w AS pd, LAG(k.c) OVER w AS pc,
            (LAG(k.o) OVER w = k.o AND LAG(k.h) OVER w = k.h AND LAG(k.l) OVER w = k.l
             AND LAG(k.c) OVER w = k.c AND LAG(k.v) OVER w = k.v) AS stale
          FROM k LEFT JOIN cal ON cal.d = k.d WINDOW w AS (PARTITION BY k.sec ORDER BY k.d)),
    val AS (SELECT *, (oncal AND nd = 1 AND o > 0 AND h > 0 AND l > 0 AND c > 0 AND v > 0
              AND MAX(o, c) <= h * (1 + 1e-6) AND l <= MIN(o, c) * (1 + 1e-6) AND l <= h * (1 + 1e-6)
              AND COALESCE(stale, 0) = 0 AND av = 1) AS valid FROM o),
    g AS (SELECT *, LAG(valid) OVER (PARTITION BY sec ORDER BY d) AS pvalid FROM val)
    SELECT sec, d, CASE WHEN valid THEN ln(h / l) END,
           CASE WHEN valid AND pd = prev_d AND pvalid AND bb = 0 THEN ln(o / pc) END
    FROM g"""
    return {(s, date.fromisoformat(d)): (r, gp) for s, d, r, gp in con.execute(sql)}


def test_independent_sql_agrees_on_every_bar(built: dict[str, pl.DataFrame]) -> None:
    ref = _sqlite_reference(fx.bars(), built["sessions"])
    p = built["prepared"]
    assert len(ref) == p.height
    mismatches = []
    for r in p.to_dicts():
        rr, rg = ref[(r["security_id"], r["session_date"])]
        for mine, theirs, name in ((r["range_log"], rr, "range"), (r["gap_signed_log"], rg, "gap")):
            if (mine is None) != (theirs is None) or (mine is not None and abs(mine - theirs) > 1e-12):
                mismatches.append((r["security_id"], r["session_date"], name, mine, theirs))
    assert mismatches == []


# ---------- thresholds and events ----------

def test_threshold_matches_independent_sql_order_statistic(built: dict[str, pl.DataFrame]) -> None:
    p = built["prepared"].filter(pl.col("security_id") == "SEC-A")
    th = trailing_thresholds(p, "range_log", PRIMARY)
    con = sqlite3.connect(":memory:")
    con.execute("CREATE TABLE v(rn INT, d TEXT, x REAL)")
    valid = p.filter(pl.col("range_log").is_not_null())
    con.executemany("INSERT INTO v VALUES (?,?,?)", [(i + 1, d.isoformat(), x) for i, (d, x) in
                                                     enumerate(zip(valid["session_date"], valid["range_log"]))])
    for r in th.filter(pl.col("range_log_thr").is_not_null()).sample(40, seed=1).to_dicts():
        n = con.execute("SELECT COUNT(*) FROM v WHERE d <= ?", (r["session_date"].isoformat(),)).fetchone()[0]
        ref = con.execute("SELECT x FROM v WHERE rn BETWEEN ? AND ? ORDER BY x LIMIT 1 OFFSET 226",
                          (n - 251, n)).fetchone()[0]
        assert r["range_log_thr"] == ref
        assert r["range_log_thr_n_obs"] == 252


def test_threshold_never_includes_target_session(built: dict[str, pl.DataFrame]) -> None:
    p = built["prepared"]
    origin, target = date(2023, 2, 14), date(2023, 2, 15)
    base = trailing_thresholds(p, "range_log", PRIMARY).filter(
        (pl.col("security_id") == "SEC-A") & (pl.col("session_date") == origin))
    poisoned = p.with_columns(range_log=pl.when((pl.col("security_id") == "SEC-A")
                                                & (pl.col("session_date") >= target)).then(99.0)
                              .otherwise(pl.col("range_log")))
    after = trailing_thresholds(poisoned, "range_log", PRIMARY).filter(
        (pl.col("security_id") == "SEC-A") & (pl.col("session_date") == origin))
    assert base.to_dicts() == after.to_dicts()
    assert base["range_log_thr_window_end"][0] <= origin


def test_insufficient_history_gives_null_not_shorter_window(built: dict[str, pl.DataFrame]) -> None:
    c = built["events"].filter(pl.col("security_id") == "SEC-C")
    assert c.height > 50
    assert c["y_range_event"].null_count() == c.height
    assert set(c["y_range_event_reason"].to_list()) == {"insufficient_history"}


def test_strict_exceedance_and_metadata() -> None:
    p = pl.DataFrame({"security_id": ["S"] * 6,
                      "session_date": [date(2023, 1, d) for d in (3, 4, 5, 6, 9, 10)],
                      "range_log": [0.1, 0.2, 0.3, 0.4, 0.5, 0.5], "gap_abs_log": [0.0] * 6})
    pol = ThresholdPolicy("t", "order_statistic", lookback=5, k=5)
    samples = pl.DataFrame({"security_id": ["S"], "forecast_origin_session": [date(2023, 1, 9)],
                            "y_range_log": [0.5], "y_gap_abs_log": [0.0]})
    out = attach_events(samples, p, pol).to_dicts()[0]
    assert out["range_thr"] == 0.5 and out["y_range_event"] is False  # equality -> 0
    assert out["range_thr_window_start"] == date(2023, 1, 3) and out["range_thr_window_end"] == date(2023, 1, 9)
    assert out["threshold_method"] == "order_statistic" and out["threshold_k"] == 5


def test_linear_variant_differs_from_order_statistic() -> None:
    import numpy as np
    w = np.arange(1, 253, dtype=float)[None, :]
    assert ThresholdPolicy("o", "order_statistic", 252, k=227).window_stat(w)[0] == 227.0
    assert ThresholdPolicy("l", "linear", 252, q=0.9).window_stat(w)[0] == pytest.approx(226.9)
