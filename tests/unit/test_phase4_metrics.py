"""Phase 4 metrics against hand-computed values (synthetic arrays only)."""

from __future__ import annotations

import math

import numpy as np
import pytest

from marketpulse.baselines import metrics as M
from marketpulse.baselines.compare import stationary_bootstrap_mean

Y = np.array([0.0, 0.0, 1.0, 1.0])
P = np.array([0.1, 0.4, 0.35, 0.8])


def test_point_metrics() -> None:
    y, yh = np.array([1.0, 2.0, 4.0]), np.array([1.5, 2.0, 2.0])
    assert M.mae(y, yh) == pytest.approx((0.5 + 0 + 2) / 3)
    assert M.rmse(y, yh) == pytest.approx(math.sqrt((0.25 + 0 + 4) / 3))


def test_probability_metrics() -> None:
    assert M.brier(Y, P) == pytest.approx((0.01 + 0.16 + 0.4225 + 0.04) / 4)
    ll = -np.mean([math.log(0.9), math.log(0.6), math.log(0.35), math.log(0.8)])
    assert M.log_loss(Y, P) == pytest.approx(ll)
    assert M.log_loss(np.array([1.0]), np.array([0.0])) == pytest.approx(-math.log(1e-15))  # clipped, finite


def test_roc_auc_and_ties_and_one_class() -> None:
    assert M.roc_auc(Y, P) == pytest.approx(0.75)
    assert M.roc_auc(np.array([0.0, 1.0]), np.array([0.5, 0.5])) == pytest.approx(0.5)
    assert M.roc_auc(np.ones(3), np.array([0.1, 0.2, 0.3])) is None
    assert M.roc_auc(np.zeros(3), np.array([0.1, 0.2, 0.3])) is None


def test_average_precision() -> None:
    assert M.average_precision(Y, P) == pytest.approx(0.5 * 1.0 + 0.5 * (2 / 3))
    assert M.average_precision(np.zeros(3), np.array([0.1, 0.2, 0.3])) is None
    # all scores tied -> precision = prevalence
    assert M.average_precision(np.array([0.0, 1.0, 0.0, 1.0]), np.full(4, 0.3)) == pytest.approx(0.5)


def test_reliability_equal_mass() -> None:
    p = np.linspace(0, 1, 23)
    y = (p > 0.5).astype(float)
    t = M.reliability_table(y, p, 10)
    assert sum(r["n"] for r in t) == 23 and len(t) == 10
    assert all(t[i]["mean_p"] <= t[i + 1]["mean_p"] for i in range(9))


def test_threshold_selected_on_validation_only() -> None:
    yv = np.array([0, 0, 1, 1, 0, 1], dtype=float)
    pv = np.array([0.1, 0.2, 0.7, 0.8, 0.3, 0.6])
    assert M.select_threshold_max_f1(yv, pv) == pytest.approx(0.6)
    assert M.select_threshold_max_f1(np.zeros(3), np.array([0.1, 0.2, 0.3])) is None
    r = M.thresholded(np.array([1.0, 0.0]), np.array([0.7, 0.4]), 0.6)
    assert (r["precision"], r["recall"], r["f1"]) == (1.0, 1.0, 1.0)


def test_block_bootstrap_deterministic_and_degenerate() -> None:
    x = np.random.default_rng(0).normal(size=200)
    a = stationary_bootstrap_mean(x, 20, 300, 7)
    assert a == stationary_bootstrap_mean(x, 20, 300, 7)
    assert a[0] < x.mean() < a[1]
    lo, hi = stationary_bootstrap_mean(np.full(50, 2.5), 10, 100, 1)
    assert lo == pytest.approx(2.5) and hi == pytest.approx(2.5)
    assert all(math.isnan(v) for v in stationary_bootstrap_mean(np.array([1.0]), 5, 10, 1))
