"""Phase 3 market features: formulas, min-periods, basis breaks, truncation/perturbation invariance."""

from __future__ import annotations

import math
from datetime import date

import polars as pl
import pytest

from marketpulse.core.calendar import session_table
from marketpulse.core.config import load_config
from marketpulse.datasets import fixtures as fx
from marketpulse.features.market import market_features
from marketpulse.labels.targets import prepare_bars

CFG = load_config("configs/features/market_v1.yaml").data


@pytest.fixture(scope="module")
def prep() -> tuple[pl.DataFrame, pl.DataFrame, pl.DataFrame]:
    sessions = session_table(fx.START, fx.END)
    raw = fx.bars()
    prepared, _ = prepare_bars(raw, sessions)
    return raw, prepared, market_features(prepared, CFG)


def _row(f: pl.DataFrame, sec: str, d: date) -> dict[str, object]:
    return f.filter((pl.col("security_id") == sec) & (pl.col("session_date") == d)).to_dicts()[0]


def test_formulas(prep: tuple[pl.DataFrame, pl.DataFrame, pl.DataFrame]) -> None:
    _, p, f = prep
    a = p.filter(pl.col("security_id") == "SEC-A").filter(pl.col("bar_valid")).sort("session_date")
    i = 300
    t, prev = a.row(i, named=True), a.row(i - 1, named=True)
    r = _row(f, "SEC-A", t["session_date"])
    assert r["close_return_1"] == pytest.approx(math.log(t["close"] / prev["close"]), abs=1e-15)
    assert r["intraday_return"] == pytest.approx(math.log(t["close"] / t["open"]), abs=1e-15)
    last5 = a["range_log"][i - 4: i + 1].to_list()
    assert r["range_log_mean_5"] == pytest.approx(sum(last5) / 5, abs=1e-15)
    assert r["range_log_max_20"] == pytest.approx(max(a["range_log"][i - 19: i + 1].to_list()), abs=1e-15)
    vols = a["volume"][i - 20: i].to_list()
    assert r["volume_ratio_20"] == pytest.approx(t["volume"] / (sum(vols) / 20), rel=1e-12)


def test_min_periods_null_not_shorter_window(prep: tuple[pl.DataFrame, pl.DataFrame, pl.DataFrame]) -> None:
    _, _, f = prep
    c = f.filter(pl.col("security_id") == "SEC-C").sort("session_date")
    assert c.filter(pl.col("n_valid_sessions") < 20)["range_log_mean_20"].null_count() == \
        c.filter(pl.col("n_valid_sessions") < 20).height
    assert c.filter(pl.col("n_valid_sessions") >= 20)["range_log_mean_20"].null_count() == 0
    assert c["range_log_mean_252"].null_count() == c.height


def test_returns_void_across_basis_break(prep: tuple[pl.DataFrame, pl.DataFrame, pl.DataFrame]) -> None:
    _, _, f = prep
    seam = _row(f, "SEC-B", date(2022, 7, 6))
    assert seam["close_return_1"] is None and seam["signed_overnight_gap"] is None
    later = _row(f, "SEC-B", date(2022, 7, 8))
    assert later["close_return_5"] is None and later["close_return_1"] is not None


def test_invalid_origin_bar_has_no_features(prep: tuple[pl.DataFrame, pl.DataFrame, pl.DataFrame]) -> None:
    _, _, f = prep
    assert f.filter((pl.col("security_id") == "SEC-A") & (pl.col("session_date") == date(2022, 12, 7))).height == 0


@pytest.mark.parametrize("cut", [date(2022, 9, 30), date(2022, 12, 14), date(2023, 2, 28)])
def test_truncation_invariance(prep: tuple[pl.DataFrame, pl.DataFrame, pl.DataFrame], cut: date) -> None:
    raw, _, full = prep
    sessions = session_table(fx.START, fx.END)
    p_trunc, _ = prepare_bars(raw.filter(pl.col("session_date") <= cut), sessions)
    trunc = market_features(p_trunc, CFG).filter(pl.col("session_date") == cut)
    ref = full.filter(pl.col("session_date") == cut).select(trunc.columns)
    assert trunc.sort("security_id").to_dicts() == ref.sort("security_id").to_dicts()


def test_future_bar_perturbation_cannot_change_origin_features(prep: tuple[pl.DataFrame, pl.DataFrame, pl.DataFrame]) -> None:
    raw, _, full = prep
    origin = date(2022, 12, 14)
    sessions = session_table(fx.START, fx.END)
    poisoned = raw.with_columns([
        pl.when(pl.col("session_date") > origin).then(pl.col(c) * 7.0).otherwise(pl.col(c)).alias(c)
        for c in ("open_split", "high_split", "low_split", "close_split", "volume")])
    # adversarial: a future bar dated AFTER the origin is also injected for SEC-C
    extra = poisoned.filter((pl.col("security_id") == "SEC-C")).tail(1).with_columns(
        session_date=pl.lit(date(2023, 3, 31)), close_split=pl.lit(1e6))
    p2, _ = prepare_bars(pl.concat([poisoned, extra]), sessions)
    f2 = market_features(p2, CFG).filter(pl.col("session_date") == origin)
    ref = full.filter(pl.col("session_date") == origin)
    assert f2.sort("security_id").to_dicts() == ref.select(f2.columns).sort("security_id").to_dicts()
