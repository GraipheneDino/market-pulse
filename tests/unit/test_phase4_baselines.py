"""Phase 4 C0-C4 and E0-E1 on deterministic synthetic frames (no real data, no performance claims)."""

from __future__ import annotations

import math
from datetime import date

import numpy as np
import polars as pl
import pytest

from marketpulse.baselines.continuous import (REGRESSORS, FitError, c0_persistence, c1_trailing_mean, c3_ewma,
                                              fit_c4, predict_c4)
from marketpulse.baselines.events import build_features, e0_frequency, fit_e1, predict_e1
from marketpulse.baselines.history import har_regressors
from marketpulse.core.calendar import session_dates

DAYS = [d for d in session_dates() if date(2022, 1, 3) <= d <= date(2022, 12, 30)][:120]


def _feats(values: list[float | None], sec: str = "S") -> pl.DataFrame:
    return pl.DataFrame({"security_id": sec, "session_date": DAYS[: len(values)], "intraday_log_range": values},
                        schema_overrides={"intraday_log_range": pl.Float64})


def _view(n: int, labels: list[float | None] | None = None, partition: list[str] | None = None, sec: str = "S") -> pl.DataFrame:
    return pl.DataFrame({
        "sample_id": [f"{sec}{i:04d}" for i in range(n)], "security_id": sec,
        "forecast_origin_session": DAYS[:n], "target_session": DAYS[1: n + 1],
        "partition": partition or ["train"] * n,
        "y": labels if labels is not None else [None] * n,
    }, schema_overrides={"y": pl.Float64})


# ---------------- continuous ----------------

def test_c0_persistence_no_forward_fill() -> None:
    v = _view(4).with_columns(intraday_log_range=pl.Series([0.01, None, 0.03, float("nan")]))
    out = c0_persistence(v, "intraday_log_range")
    assert out["yhat"].to_list() == [0.01, None, 0.03, None]
    assert out["reason"].to_list() == [None, "origin_value_missing", None, "origin_value_missing"]


def test_c1_reads_stat_and_flags_missing() -> None:
    v = _view(2).with_columns(range_log_mean_5=pl.Series([None, 0.02], dtype=pl.Float64))
    out = c1_trailing_mean(v, "range_log", 5)
    assert out["yhat"].to_list() == [None, 0.02] and out["reason"].to_list() == ["insufficient_history", None]


def _ewma_ref(xs: list[float | None], span: int) -> list[float | None]:
    a, s, n, out = 2 / (span + 1), None, 0, []
    for x in xs:
        if x is not None:
            s = x if s is None else (1 - a) * s + a * x
            n += 1
        out.append(s if n >= span else None)
    return out


def test_c3_ewma_matches_reference_skipping_invalid() -> None:
    rng = np.random.default_rng(3)
    xs: list[float | None] = [float(v) for v in rng.uniform(0.005, 0.05, 40)]
    xs[7] = None
    xs[8] = None
    out = c3_ewma(_view(40), _feats(xs), "intraday_log_range", 5)
    for got, ref in zip(out["yhat"].to_list(), _ewma_ref(xs, 5)):
        assert (got is None and ref is None) or got == pytest.approx(ref, abs=1e-15)
    assert out["yhat"].to_list()[:4] == [None] * 4  # warm-up


def test_c3_future_values_do_not_change_past_forecasts() -> None:
    xs = [0.01 + 0.001 * i for i in range(40)]
    base = c3_ewma(_view(40), _feats(xs), "intraday_log_range", 5)["yhat"].to_list()
    poisoned = xs[:20] + [9.9] * 20
    after = c3_ewma(_view(40), _feats(poisoned), "intraday_log_range", 5)["yhat"].to_list()
    assert base[:20] == after[:20] and base[20:] != after[20:]


def test_har_regressors_use_history_up_to_origin_only() -> None:
    xs: list[float | None] = [0.01 + 0.0005 * i for i in range(60)]
    xs[30] = None                                       # invalid origin session
    reg = har_regressors(_view(60), _feats(xs), "intraday_log_range", 1e-4)
    r = reg.sort("forecast_origin_session").to_dicts()
    assert r[30]["z_t"] is None                         # no carry-forward of z_t
    valid = [x for x in xs[:29 + 1] if x is not None]
    assert r[29]["z_mean_22"] == pytest.approx(np.mean(np.log(np.array(valid[-22:]) + 1e-4)))
    assert r[20]["z_mean_22"] is None                   # < 22 valid observations
    poisoned = xs[:41] + [5.0] * 19
    r2 = har_regressors(_view(60), _feats(poisoned), "intraday_log_range", 1e-4).sort("forecast_origin_session").to_dicts()
    assert r[:41] == r2[:41]


def _har_world(n: int = 110, seed: int = 5) -> tuple[pl.DataFrame, pl.DataFrame]:
    rng = np.random.default_rng(seed)
    xs = list(np.exp(rng.normal(-4, 0.4, n + 1)))
    feats = _feats(xs[:n])
    part = ["train"] * 70 + ["validation"] * 20 + ["test"] * (n - 90)
    return _view(n, labels=xs[1: n + 1], partition=part).rename({"y": "y_range_log"}), feats


def test_c4_fit_uses_training_rows_only_and_predicts_nonnegative() -> None:
    v, f = _har_world()
    fit = fit_c4(v, f, "intraday_log_range", "y_range_log", ["train"])
    assert fit.rank == 4 and fit.n_train == 70 - 21 and fit.train_partitions == ["train"]
    assert "y_range_log" not in REGRESSORS
    pred, clipped = predict_c4(v, f, "intraday_log_range", fit)
    vals = pred["yhat"].drop_nulls().to_numpy()
    assert np.all(np.isfinite(vals)) and np.all(vals >= 0) and clipped == 0
    # mutate every non-train label: fitted parameters must not move
    v2 = v.with_columns(y_range_log=pl.when(pl.col("partition") == "train").then(pl.col("y_range_log")).otherwise(123.0))
    assert fit_c4(v2, f, "intraday_log_range", "y_range_log", ["train"]).beta == fit.beta


def test_c4_fails_safely() -> None:
    v, f = _har_world()
    with pytest.raises(FitError) as e1:
        fit_c4(v, _feats([0.02] * 110), "intraday_log_range", "y_range_log", ["train"])
    assert e1.value.reason == "singular_design"
    with pytest.raises(FitError) as e2:
        fit_c4(v.head(23), f, "intraday_log_range", "y_range_log", ["train"])
    assert e2.value.reason == "insufficient_history"
    with pytest.raises(FitError) as e3:
        fit_c4(v.with_columns(y_range_log=pl.lit(None, pl.Float64)), f, "intraday_log_range", "y_range_log", ["train"])
    assert e3.value.reason == "empty_training"
    with pytest.raises(FitError) as e4:
        fit_c4(v.with_columns(partition=pl.lit("test")), f, "intraday_log_range", "y_range_log", ["train"])
    assert e4.value.reason == "empty_training"


# ---------------- events ----------------

def test_e0_uses_only_labels_known_at_origin() -> None:
    labels = [1.0, 0.0, 0.0, 1.0, 0.0, 0.0]
    v = _view(6, labels=labels).rename({"y": "y_ev"})
    out = e0_frequency(v, "y_ev", window=3, min_n=2, alpha=1.0, beta=9.0)
    raw = out.filter(pl.col("model") == "E0_trailing").sort("sample_id")["p"].to_list()
    sm = out.filter(pl.col("model") == "E0_smoothed").sort("sample_id")
    # origin i may use labels with target_session <= origin_i, i.e. samples 0..i-1
    assert raw[:2] == [None, None]                      # n = 0, 1 < min_n
    assert raw[2] == pytest.approx(0.5)                 # labels of samples 0,1
    assert raw[5] == pytest.approx(1 / 3)               # window 3: samples 2,3,4
    assert sm["p"][0] == pytest.approx(0.1)             # prior only
    assert sm["p"][2] == pytest.approx((1 + 1) / (2 + 10))
    v2 = v.with_columns(y_ev=pl.Series([1.0, 0.0, 0.0, 1.0, 1.0, 1.0]))   # mutate labels of samples 4,5
    out2 = e0_frequency(v2, "y_ev", 3, 2, 1.0, 9.0).filter(pl.col("model") == "E0_trailing").sort("sample_id")["p"].to_list()
    assert out2[:5] == raw[:5]


def test_e1_recovers_group_rates_and_preprocessing_is_train_only() -> None:
    g = np.r_[np.zeros(100), np.ones(100)]
    y = np.r_[np.r_[np.ones(20), np.zeros(80)], np.r_[np.ones(60), np.zeros(40)]]
    feat = pl.DataFrame({"sample_id": [f"r{i:03d}" for i in range(200)], "x": g})
    fit = fit_e1(feat, y, C=1e8, max_iter=100, tol=1e-10, sep_limit=30)
    p = predict_e1(feat, fit)["p"].to_numpy()
    assert fit.converged and p[:100].mean() == pytest.approx(0.2, abs=1e-6) and p[100:].mean() == pytest.approx(0.6, abs=1e-6)
    assert fit.diagnostics["grad_norm"] < 1e-6
    shifted = feat.with_columns(x=pl.col("x") * 1000 + 5)        # evaluation-time distribution shift
    assert predict_e1(shifted, fit)["p"].to_numpy()[0] != p[0]   # uses TRAIN mean/std, not refitted


def test_e1_fails_safely_and_flags_separation() -> None:
    feat = pl.DataFrame({"sample_id": ["a", "b", "c", "d"], "x": [0.0, 1.0, 2.0, 3.0]})
    with pytest.raises(FitError) as e:
        fit_e1(feat, np.zeros(4), 1.0, 100, 1e-8, 30)
    assert e.value.reason == "one_class_training"
    with pytest.raises(FitError) as e2:
        fit_e1(feat.with_columns(x=pl.lit(None, pl.Float64)), np.array([0.0, 1.0, 0.0, 1.0]), 1.0, 100, 1e-8, 30)
    assert e2.value.reason == "all_missing"
    sep = fit_e1(feat, np.array([0.0, 0.0, 1.0, 1.0]), C=1e8, max_iter=60, tol=1e-12, sep_limit=30)
    assert sep.separation_suspected


def test_e1_missing_imputed_with_train_median_and_indicator() -> None:
    feat = pl.DataFrame({"sample_id": [f"s{i}" for i in range(8)], "x": [1.0, 2.0, None, 4.0, 5.0, 6.0, None, 8.0]})
    fit = fit_e1(feat, np.array([0, 0, 1, 0, 1, 1, 0, 1.0]), 1.0, 100, 1e-10, 30)
    assert fit.medians["x"] == pytest.approx(4.5) and "x__missing" in fit.columns


def test_build_features_ratio_guards() -> None:
    df = pl.DataFrame({"sample_id": ["a", "b", "c"], "n": [0.02, 0.03, None], "t": [0.04, 0.0, 0.05]})
    f = build_features(df, [{"name": "rel", "num": "n", "den": "t"}])
    assert f["rel"].to_list() == [0.5, None, None]
