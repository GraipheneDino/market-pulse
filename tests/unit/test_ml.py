"""Unit tests: Phase 5 folds, design matrices, linear models, search, label firewall and test lock."""

from __future__ import annotations

import json
import subprocess
from datetime import date, timedelta
from pathlib import Path

import numpy as np
import polars as pl
import pytest

from marketpulse.ml import design as D
from marketpulse.ml import folds as FO
from marketpulse.ml import linear as L
from marketpulse.ml import search as SE
from marketpulse.ml import testlock as TL
from marketpulse.ml.tasks import TASKS, firewall


def _panel() -> tuple[np.ndarray, np.ndarray]:
    days = [date(2014, 1, 1) + timedelta(days=i) for i in range(0, 365 * 6, 1) if (date(2014, 1, 1) + timedelta(days=i)).weekday() < 5]
    t = np.array(days, dtype="datetime64[D]")
    part = np.where(t < np.datetime64("2019-01-01"), "train", np.where(t < np.datetime64("2019-07-01"), "validation", "test"))
    return np.repeat(part, 2), np.repeat(t, 2)


def test_rolling_folds_are_isolated_with_embargo() -> None:
    part, t = _panel()
    folds = FO.make_folds({"rolling_years": [2016, 2017], "frozen_validation": True, "embargo_sessions": 1})
    assert [f.name for f in folds] == ["Y2016", "Y2017", "VAL"]
    for f in folds:
        fit, ev = FO.fold_masks(part, t, f)
        assert t[fit].max() < t[ev].min()
        assert set(np.unique(part[fit])) == {"train"} and "test" not in set(np.unique(part[ev]))
        gap_sessions = np.unique(t[(t > t[fit].max()) & (t < t[ev].min())])
        assert gap_sessions.size >= 1                      # the embargo session is excluded from the fit
    fit, ev = FO.fold_masks(part, t, folds[0])
    assert str(t[ev].min()) == "2016-01-01" and str(t[ev].max()) == "2016-12-30"


def test_fold_refuses_test_rows_and_overlap() -> None:
    part, t = _panel()
    bad = FO.Fold("BAD", ("test",), None, None, ("train",), 1)
    with pytest.raises(FO.FitIsolationError):
        FO.fold_masks(part, t, bad)
    leaky = FO.Fold("LEAK", ("validation",), None, None, ("train", "test"), 1)
    with pytest.raises(FO.FitIsolationError):
        FO.fold_masks(part, t, leaky)
    with pytest.raises(FO.FitIsolationError):
        FO.final_fit_mask(part, ("train", "test"))
    with pytest.raises(FO.FitIsolationError):
        FO.final_fit_mask(part, ("train", "calibration"))


def test_feature_sets_contain_no_target_or_identity_columns() -> None:
    mcols = ["intraday_log_range", "abs_overnight_gap", "range_log_mean_20", "volume_z_20", "origin_split_event"]
    for name, task in TASKS.items():
        for fs in ("F1", "F2"):
            names = D.feature_names(task, fs, mcols)
            D.assert_no_target(names)
            assert "ewma_5" in names and "ewma_20" in names
            if task.kind == "event":
                assert task.threshold in names
    assert D.feature_names(TASKS["GAP_CONT"], "F1", mcols)[0] == "abs_overnight_gap"
    with pytest.raises(D.DesignError):
        D.feature_names(TASKS["RANGE_CONT"], "F2", mcols + ["y_range_log"])
    with pytest.raises(D.DesignError):
        D.matrix(pl.DataFrame({"partition": ["train"]}), ["partition"])


def test_matrix_casts_and_masks_non_finite() -> None:
    df = pl.DataFrame({"a": [1.0, float("inf"), None], "b": [True, False, True]})
    X = D.matrix(df, ["a", "b"])
    assert X.dtype == np.float32 and np.isnan(X[1, 0]) and np.isnan(X[2, 0]) and X[:, 1].tolist() == [1.0, 0.0, 1.0]


def test_ridge_log_target_recovers_median_relationship() -> None:
    rng = np.random.default_rng(0)
    X = rng.normal(size=(20000, 3))
    X[rng.random(20000) < 0.1, 2] = np.nan
    z = -4.0 + 0.5 * X[:, 0] + rng.normal(0, 0.3, 20000)
    y = np.exp(z)
    f = L.fit_ridge(X, y, lam=1e-4)
    pred = L.predict_ridge(f, X)
    assert np.median(np.abs(np.log(pred + f.eps) - (z - 0 * z))) < 0.3
    assert f.prep.miss_cols.tolist() == [2] and pred.min() >= 0.0
    heavy = L.fit_ridge(X, y, lam=10.0)
    assert np.abs(heavy.beta[1:]).sum() < np.abs(f.beta[1:]).sum()


def test_logit_fits_and_penalty_shrinks() -> None:
    rng = np.random.default_rng(1)
    X = rng.normal(size=(20000, 2))
    p = 1 / (1 + np.exp(-(-2.0 + 1.5 * X[:, 0])))
    y = (rng.random(20000) < p).astype(float)
    f = L.fit_logit(X, y, lam=1e-6)
    assert f.converged and f.beta[1] == pytest.approx(1.5, abs=0.1)
    assert abs(L.fit_logit(X, y, lam=1.0).beta[1]) < abs(f.beta[1])
    with pytest.raises(ValueError):
        L.fit_logit(X, np.zeros(20000), lam=1e-3)


def test_search_is_seeded_and_inside_ranges() -> None:
    ranges = {"num_leaves": [15, 127], "learning_rate": [0.01, 0.1], "min_data_in_leaf": [100, 5000],
              "feature_fraction": [0.5, 1.0], "lambda_l2": [0.0, 10.0]}
    a, b = SE.sample_configs(12, 20261217, ranges), SE.sample_configs(12, 20261217, ranges)
    assert a == b and len({c["config_id"] for c in a}) == 12
    for c in a:
        assert 15 <= c["num_leaves"] <= 127 and 0.01 <= c["learning_rate"] <= 0.1
        assert 100 <= c["min_data_in_leaf"] <= 5000 and 0.5 <= c["feature_fraction"] <= 1.0


def test_label_firewall_nulls_test_labels_only() -> None:
    df = pl.DataFrame({"partition": ["train", "validation", "test"], "y_range_log": [0.1, 0.2, 0.3],
                       "y_range_event": [True, False, True], "range_thr": [1.0, 1.0, 1.0]})
    out = firewall(df)
    assert out["y_range_log"].to_list() == [0.1, 0.2, None]
    assert out["y_range_event"].to_list() == [True, False, None]
    assert out["range_thr"].to_list() == [1.0, 1.0, 1.0]          # thresholds are origin-time features


def _git(cwd: Path, *args: str) -> None:
    subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True)


def test_testlock_requires_commits_and_allows_one_unlock(tmp_path: Path) -> None:
    _git(tmp_path, "init", "-q")
    _git(tmp_path, "config", "user.email", "t@example.invalid")
    _git(tmp_path, "config", "user.name", "t")
    (tmp_path / "README").write_text("x\n", encoding="utf-8")
    _git(tmp_path, "add", "README")
    _git(tmp_path, "commit", "-q", "-m", "init")
    (tmp_path / "pre.md").write_text("plan v1\n", encoding="utf-8")
    (tmp_path / "freeze.json").write_text("{}\n", encoding="utf-8")
    problems = TL.unlock_ready(tmp_path, ["pre.md"], ["freeze.json"])
    assert any("dirty" in p for p in problems) and any("not committed" in p for p in problems)
    _git(tmp_path, "add", ".")
    _git(tmp_path, "commit", "-q", "-m", "freeze")
    assert TL.unlock_ready(tmp_path, ["pre.md"], ["freeze.json"]) == []
    with pytest.raises(TL.TestLockError):
        TL.require_logged_unlock(tmp_path, "pre.md")
    entry = TL.append_unlock(tmp_path, "5", "pre.md", "test")
    assert {"utc", "revision", "preregistration_sha256"} <= set(entry) and entry["dirty"] is False
    assert TL.require_logged_unlock(tmp_path, "pre.md")["revision"] == entry["revision"]
    _git(tmp_path, "add", ".")
    _git(tmp_path, "commit", "-q", "-m", "log")
    assert any("already unlocked" in p for p in TL.unlock_ready(tmp_path, ["pre.md"], ["freeze.json"]))
    log = (tmp_path / TL.LOG_REL).read_text(encoding="utf-8").splitlines()
    assert len(log) == 1 and json.loads(log[0])["phase"] == "5"
