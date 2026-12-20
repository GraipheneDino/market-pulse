"""Unit tests: comparison inference, calibration, intervals, regimes and shift diagnostics."""

from __future__ import annotations

from datetime import date, timedelta

import numpy as np
import polars as pl
import pytest

from marketpulse.baselines.metrics import mae, pinball as pinball_metric
from marketpulse.evaluation import calibration as C
from marketpulse.evaluation import inference as I
from marketpulse.evaluation import intervals as Q
from marketpulse.evaluation import regimes as R
from marketpulse.evaluation import shift as S


# ----------------------------------------------------------------------------- inference
@pytest.mark.parametrize(("t", "df", "p_two"), [(2.228, 10, 0.0500), (3.0, 4, 0.0400), (1.96, 1e7, 0.0500), (0.0, 7, 1.0)])
def test_t_cdf_matches_reference_values(t: float, df: float, p_two: float) -> None:
    assert 2 * (1 - I.t_cdf(t, df)) == pytest.approx(p_two, abs=2e-4)
    assert I.t_cdf(-t, df) == pytest.approx(1 - I.t_cdf(t, df), abs=1e-12)


def test_t_ppf_inverts_cdf() -> None:
    assert I.t_ppf(0.975, 30) == pytest.approx(2.0423, abs=1e-3)
    assert I.t_cdf(I.t_ppf(0.9, 12), 12) == pytest.approx(0.9, abs=1e-9)


def test_newey_west_lag_rule_and_lrv() -> None:
    assert [I.newey_west_lag(n) for n in (100, 252, 375, 500)] == [4, 4, 5, 5]
    x = np.random.default_rng(1).normal(0, 2.0, 20000)
    lrv, lag = I.newey_west_lrv(x)
    assert lrv == pytest.approx(4.0, rel=0.08) and lag == I.newey_west_lag(20000)
    # positively autocorrelated series: the long-run variance exceeds the plain variance
    e = np.random.default_rng(2).normal(size=5001)
    ar = e[1:] + 0.8 * e[:-1]
    assert I.newey_west_lrv(ar)[0] > ar.var() * 1.5


def test_diebold_mariano_detects_shift_and_not_noise() -> None:
    rng = np.random.default_rng(3)
    null = I.diebold_mariano(rng.normal(0, 1, 500))
    alt = I.diebold_mariano(rng.normal(0.3, 1, 500))
    assert null.p_two_sided > 0.01 and alt.p_two_sided < 1e-6 and alt.mean_diff > 0
    assert alt.df == 499 and alt.lag == 5
    flat = I.diebold_mariano(np.zeros(50))
    assert flat.dm_stat == 0.0 and flat.p_two_sided == 1.0


def test_holm_step_down() -> None:
    h = I.holm({"P1": 0.01, "P2": 0.04, "P3": 0.03, "P4": 0.2})
    assert h["P1"]["p_holm"] == pytest.approx(0.04) and h["P1"]["reject"]
    assert h["P3"]["p_holm"] == pytest.approx(0.09) and h["P2"]["p_holm"] == pytest.approx(0.09)
    assert not h["P2"]["reject"] and h["P4"]["p_holm"] == pytest.approx(0.2)


def test_tost_equivalence_and_non_equivalence() -> None:
    rng = np.random.default_rng(4)
    eq = I.tost(rng.normal(0, 0.001, 500), ref_loss=1.0, delta_rel=0.02)
    assert eq.equivalent and eq.ci90_lo > -0.02 and eq.ci90_hi < 0.02
    far = I.tost(rng.normal(0.05, 0.001, 500), ref_loss=1.0, delta_rel=0.02)
    assert not far.equivalent
    noisy = I.tost(rng.normal(0, 1.0, 100), ref_loss=1.0, delta_rel=0.02)
    assert not noisy.equivalent


def test_precision_rule_and_verdicts() -> None:
    assert I.precision_rule(-0.01, 0.01, 1.0, 0.02)["equivalence_attainable"]
    assert not I.precision_rule(-0.10, 0.10, 1.0, 0.02)["equivalence_attainable"]
    assert I.verdict(0.01, 0.2, 0.05, None) == "improvement"
    assert I.verdict(0.01, -0.2, 0.05, True) == "worse"
    assert I.verdict(0.30, 0.0, 0.05, True) == "equivalent_within_delta"
    assert I.verdict(0.30, 0.0, 0.05, None) == "inconclusive"


# ----------------------------------------------------------------------------- calibration
def _miscalibrated(n: int, seed: int) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    rng = np.random.default_rng(seed)
    z = rng.normal(0, 1.5, n)
    p_true = C.sigmoid(z)
    y = (rng.random(n) < p_true).astype(float)
    p_over = C.sigmoid(2.0 * z + 0.5)        # over-confident and biased
    return p_true, p_over, y


def test_platt_recovers_identity_and_fixes_overconfidence() -> None:
    p_true, p_over, y = _miscalibrated(40000, 5)
    ident = C.fit_platt(p_true, y)
    assert ident.b == pytest.approx(1.0, abs=0.06) and ident.a == pytest.approx(0.0, abs=0.05)
    f = C.fit_platt(p_over, y)
    assert f.b == pytest.approx(0.5, abs=0.04)
    fixed = C.apply_platt(f, p_over)
    assert np.mean((fixed - y) ** 2) < np.mean((p_over - y) ** 2)


def test_isotonic_is_monotone_and_improves_brier() -> None:
    _, p_over, y = _miscalibrated(20000, 6)
    fit = C.fit_isotonic(p_over, y)
    assert all(a <= b + 1e-15 for a, b in zip(fit.y, fit.y[1:]))
    out = C.apply_isotonic(fit, p_over)
    assert np.mean((out - y) ** 2) < np.mean((p_over - y) ** 2)
    assert out.min() >= C.EPS and out.max() <= 1 - C.EPS


def test_isotonic_pav_small_example() -> None:
    fit = C.fit_isotonic(np.array([0.1, 0.2, 0.3, 0.4]), np.array([0.0, 1.0, 0.0, 1.0]))
    assert fit.y == pytest.approx([0.0, 0.5, 1.0])
    assert C.apply_isotonic(fit, np.array([0.05, 0.25, 0.3, 0.9])) == pytest.approx([C.EPS, 0.5, 0.5, 1 - C.EPS])


def test_online_platt_uses_only_known_outcomes() -> None:
    d0 = date(2022, 1, 3)
    origins = np.array([d0 + timedelta(days=i // 10) for i in range(300)])
    targets = origins + timedelta(days=1)
    rng = np.random.default_rng(7)
    p = rng.uniform(0.05, 0.95, 300)
    y = (rng.random(300) < p).astype(float)
    init_p = rng.uniform(0.05, 0.95, 500)
    init_y = (rng.random(500) < init_p).astype(float)
    out, log = C.online_platt(p, y, origins, targets, init_p, init_y, refit_every=5)
    assert out.shape == p.shape and np.all((out > 0) & (out < 1))
    for entry in log:
        if entry["max_target_used"] is not None:
            assert entry["max_target_used"] <= entry["origin"]
    assert log[0]["n_eval_outcomes"] == 0


def test_calibration_diagnostics() -> None:
    p_true, p_over, y = _miscalibrated(40000, 8)
    good = C.calibration_slope_intercept(p_true, y)
    assert good["slope"] == pytest.approx(1.0, abs=0.06) and abs(good["intercept_slope_fixed_1"]) < 0.05
    assert C.calibration_slope_intercept(p_over, y)["slope"] < 0.7
    assert C.ece(p_true, y) < C.ece(p_over, y)
    dec = C.brier_decomposition(p_true, y)
    assert dec["brier"] == pytest.approx(dec["reliability"] - dec["resolution"] + dec["uncertainty"], abs=0.01)


# ----------------------------------------------------------------------------- intervals
def test_pinball_identities() -> None:
    rng = np.random.default_rng(9)
    y, q = rng.normal(size=1000), rng.normal(size=1000)
    assert Q.pinball(y, q, 0.5) == pytest.approx(mae(y, q) / 2)
    assert pinball_metric(y, q, 0.9) == pytest.approx(Q.pinball(y, q, 0.9))
    assert Q.coverage(np.array([1.0, 2.0, 3.0]), np.array([2.0, 2.0, 2.0])) == pytest.approx(2 / 3)


def test_aci_moves_coverage_toward_target_and_respects_time() -> None:
    d0 = date(2022, 1, 3)
    n_days, per_day = 300, 50
    origins = np.repeat(np.array([d0 + timedelta(days=i) for i in range(n_days)]), per_day)
    targets = origins + timedelta(days=1)
    rng = np.random.default_rng(10)
    y = rng.exponential(1.0, origins.size) * 1.5          # scale shift: the static q90 under-covers
    q = np.full(origins.size, np.log(10.0))                # true q90 of Exp(1)
    init_scores = rng.exponential(1.0, 2000) - np.log(10.0)
    init_t = np.repeat(np.array([d0 - timedelta(days=i + 1) for i in range(40)]), 50)
    bound, log = Q.aci_upper(q, y, origins, targets, init_scores, init_t, alpha=0.1, gamma=0.01)
    static_cov = Q.coverage(y, q)
    late = origins >= d0 + timedelta(days=150)
    assert static_cov < 0.85
    assert abs(Q.coverage(y[late], bound[late]) - 0.9) < abs(static_cov - 0.9)
    assert log[0]["n_scores"] == init_scores.size        # no evaluation outcome known at the first origin


# ----------------------------------------------------------------------------- regimes and shift
def test_regime_cutpoints_frozen_on_train() -> None:
    days = [date(2018, 1, 1) + timedelta(days=i) for i in range(30)]
    rows = pl.DataFrame({"forecast_origin_session": days * 2,
                         "partition": (["train"] * 15 + ["test"] * 15) * 2,
                         "range_log_mean_20": [float(i) for i in range(30)] * 2})
    daily = R.daily_regime_variable(rows)
    cut = R.freeze_cutpoints(daily)
    assert cut["fit_dates"] == 15 and cut["q67"] <= 14.0
    lab = R.label_regimes(daily, cut)
    assert set(lab.filter(pl.col("partition") == "test")["regime"].unique().to_list()) == {"high"}


def test_shift_metrics() -> None:
    rng = np.random.default_rng(11)
    a = rng.normal(size=20000)
    assert S.psi(a, rng.normal(size=20000)) < 0.01
    assert S.psi(a, rng.normal(1.0, 1, 20000)) > 0.25
    assert S.wasserstein_1d(a, a + 0.7) == pytest.approx(0.7, abs=0.01)
    z = np.r_[rng.normal(0, 1, 200), rng.normal(1.5, 1, 100)]
    res = S.cusum(z)
    assert res["alarms"] and res["alarms"][0]["index"] >= 200
