"""Truncation invariance for Phase 4 forecasts: a forecast at origin T must be identical whether the
inputs contain data after T or not. This catches one-session look-ahead (t+1), which a test-period
poisoning test cannot see for pre-test origins."""

from __future__ import annotations

import sys
from datetime import date
from pathlib import Path

import numpy as np
import polars as pl
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from phase4_support import build_phase3_fixture  # noqa: E402

from marketpulse.baselines.continuous import c0_persistence, c3_ewma, fit_c4, predict_c4  # noqa: E402
from marketpulse.baselines.events import build_features, e0_frequency, fit_e1, predict_e1  # noqa: E402

ORIGINS = [date(2022, 9, 14), date(2022, 11, 4), date(2023, 2, 1)]


@pytest.fixture(scope="module")
def data(tmp_path_factory: pytest.TempPathFactory) -> dict[str, pl.DataFrame]:
    b = build_phase3_fixture(tmp_path_factory.mktemp("p3"))
    feats = pl.read_parquet(b / "features" / "market.parquet")
    cont = pl.read_parquet(b / "datasets" / "range_continuous" / "market_only.parquet")
    ev = pl.read_parquet(b / "datasets" / "range_event" / "market_only.parquet")
    return {"feats": feats, "cont": cont, "ev": ev}


def _upto(df: pl.DataFrame, col: str, t: date) -> pl.DataFrame:
    return df.filter(pl.col(col) <= t)


@pytest.mark.parametrize("t", ORIGINS)
@pytest.mark.parametrize("span", [5, 20])
def test_ewma_truncation_invariant(data: dict[str, pl.DataFrame], t: date, span: int) -> None:
    v = data["cont"]
    full = c3_ewma(v, data["feats"], "intraday_log_range", span)
    trunc = c3_ewma(v, _upto(data["feats"], "session_date", t), "intraday_log_range", span)
    ids = v.filter(pl.col("forecast_origin_session") <= t)["sample_id"].implode()
    a, b = full.filter(pl.col("sample_id").is_in(ids)).sort("sample_id"), trunc.filter(pl.col("sample_id").is_in(ids)).sort("sample_id")
    assert a.height > 0 and a.equals(b)


@pytest.mark.parametrize("t", ORIGINS)
def test_c0_and_c4_predictions_truncation_invariant(data: dict[str, pl.DataFrame], t: date) -> None:
    v = data["cont"].with_columns(partition=pl.when(pl.col("target_session") <= date(2022, 8, 31))
                                  .then(pl.lit("train")).otherwise(pl.lit("test")))
    fit = fit_c4(v, data["feats"], "intraday_log_range", "y_range_log", ["train"])
    ids = v.filter(pl.col("forecast_origin_session") <= t)["sample_id"].implode()
    tf = _upto(data["feats"], "session_date", t)
    a, _ = predict_c4(v, data["feats"], "intraday_log_range", fit)
    b, _ = predict_c4(v, tf, "intraday_log_range", fit)
    assert a.filter(pl.col("sample_id").is_in(ids)).sort("sample_id").equals(b.filter(pl.col("sample_id").is_in(ids)).sort("sample_id"))
    vf = v.join(data["feats"].select("security_id", pl.col("session_date").alias("forecast_origin_session"),
                                     "intraday_log_range"), on=["security_id", "forecast_origin_session"], how="left")
    vt = v.join(tf.select("security_id", pl.col("session_date").alias("forecast_origin_session"), "intraday_log_range"),
                on=["security_id", "forecast_origin_session"], how="left")
    c_a = c0_persistence(vf, "intraday_log_range").filter(pl.col("sample_id").is_in(ids)).sort("sample_id")
    c_b = c0_persistence(vt, "intraday_log_range").filter(pl.col("sample_id").is_in(ids)).sort("sample_id")
    assert c_a.equals(c_b)


@pytest.mark.parametrize("t", ORIGINS)
def test_e0_truncation_invariant(data: dict[str, pl.DataFrame], t: date) -> None:
    v = data["ev"]
    full = e0_frequency(v, "y_range_event", 60, 30, 1.0, 9.0)
    # remove every label not yet observable at T (target_session > T); keep rows so ids align
    vt = v.with_columns(y_range_event=pl.when(pl.col("target_session") <= t).then(pl.col("y_range_event")))
    trunc = e0_frequency(vt, "y_range_event", 60, 30, 1.0, 9.0)
    ids = v.filter(pl.col("forecast_origin_session") <= t)["sample_id"].implode()
    a = full.filter(pl.col("sample_id").is_in(ids)).sort("model", "sample_id")
    b = trunc.filter(pl.col("sample_id").is_in(ids)).sort("model", "sample_id")
    assert a.height > 0 and a.equals(b)


def test_e1_prediction_uses_only_origin_features(data: dict[str, pl.DataFrame]) -> None:
    v = data["ev"]
    spec = [{"name": "r", "num": "range_log_mean_5", "den": "range_thr"}]
    vf = v.join(data["feats"].select("security_id", pl.col("session_date").alias("forecast_origin_session"),
                                     "range_log_mean_5"), on=["security_id", "forecast_origin_session"], how="left")
    feat = build_features(vf, spec).sort("sample_id")
    y = vf.sort("sample_id")["y_range_event"].cast(pl.Int64).to_numpy()
    fit = fit_e1(feat, y, 1.0, 100, 1e-10, 30)
    t = ORIGINS[1]
    tf = _upto(data["feats"], "session_date", t)
    vt = v.join(tf.select("security_id", pl.col("session_date").alias("forecast_origin_session"), "range_log_mean_5"),
                on=["security_id", "forecast_origin_session"], how="left")
    ids = v.filter(pl.col("forecast_origin_session") <= t)["sample_id"].implode()
    pa = predict_e1(feat.filter(pl.col("sample_id").is_in(ids)), fit)["p"].to_numpy()
    pb = predict_e1(build_features(vt, spec).filter(pl.col("sample_id").is_in(ids)).sort("sample_id"), fit)["p"].to_numpy()
    assert np.array_equal(pa, pb)
