"""Phase 7 end-to-end on the synthetic fixture: freeze isolation, strictly online methods, families, the test lock."""

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path
from types import ModuleType, SimpleNamespace

import numpy as np
import polars as pl
import pytest

ROOT = Path(__file__).resolve().parents[2]
pytest.importorskip("lightgbm")
sys.path.insert(0, str(ROOT / "src"))

from marketpulse.evaluation import calibration as CB  # noqa: E402
from marketpulse.ml import phase7 as P7  # noqa: E402


def mp7() -> ModuleType:
    spec = importlib.util.spec_from_file_location("mp7_cli", ROOT / "scripts" / "phase7" / "mp7.py")
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    sys.modules["mp7_cli"] = mod
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture(scope="module")
def run(tmp_path_factory: pytest.TempPathFactory) -> tuple[dict, Path, ModuleType]:
    cli = mp7()
    out = tmp_path_factory.mktemp("p7")
    return cli.run_fixture(out), out, cli


def test_fixture_families_and_stamp(run: tuple[dict, Path, ModuleType]) -> None:
    res, out, _ = run
    assert res["evidence_status"].startswith("SYNTHETIC")
    assert set(res["evaluate"]["H5"]) == {"H5_RANGE_EVENT", "H5_GAP_EVENT", "H5_RANGE_CONT_q90", "H5_GAP_CONT_q90"}
    assert len(res["evaluate"]["H4"]) == 4
    fam = pl.read_csv(out / "reports" / "test" / "primary_H4_H5.csv")
    assert set(fam["family"].unique().to_list()) == {"H4", "H5"}
    assert fam["p_holm"].is_not_null().all() and fam["verdict"].is_not_null().all()
    results = json.loads((out / "reports" / "test" / "test_results.json").read_text(encoding="utf-8"))
    assert "exchangeability" in results["caveat"]
    for f in ("calibration_metrics.csv", "reliability.csv", "interval_metrics.csv", "feature_drift_top.csv",
              "target_drift.csv", "error_drift.csv", "news_coverage_drift.csv", "calibration_drift.csv"):
        assert (out / "reports" / "test" / f).is_file(), f


def test_calibrators_fitted_only_on_the_calibration_partition(run: tuple[dict, Path, ModuleType]) -> None:
    _, out, cli = run
    ctx = cli.fixture_ctx(out)
    part = ctx.cfg7["calibration"]["partition"]
    b = ctx.spec5.split_cfg["boundaries"][part]
    frz = json.loads((out / "reports" / "freeze.json").read_text(encoding="utf-8"))
    for t, models in frz["calibrators"].items():
        for label, f in models.items():
            assert str(b["start"]) <= f["platt"]["fit_first"] and f["platt"]["fit_last"] <= str(b["end"]), (t, label)
    for t, f in frz["conformal"].items():
        assert str(b["start"]) <= f["fit_first"] and f["fit_last"] <= str(b["end"]), t


def test_online_methods_use_only_known_outcomes(run: tuple[dict, Path, ModuleType]) -> None:
    _, out, _ = run
    res = json.loads((out / "reports" / "test" / "test_results.json").read_text(encoding="utf-8"))
    for t, log in res["online_platt_refits"].items():
        assert log, t
        for e in log:
            assert e["max_target_used"] is None or e["max_target_used"] <= e["origin"], (t, e)
    for t, log in res["aci"].items():
        assert log and all(0.0 <= e["alpha_t"] <= 1.0 or np.isfinite(e["alpha_t"]) for e in log), t


def test_assert_fit_window_refuses_rows_outside_the_partition() -> None:
    d = np.array(["2020-06-30", "2020-07-01"], dtype="datetime64[D]")
    with pytest.raises(AssertionError):
        CB.assert_fit_window(d, np.datetime64("2020-07-01"), np.datetime64("2021-12-30"), "x")


def _dummy() -> SimpleNamespace:
    return SimpleNamespace(prereg="experiments/preregistrations/phase7_v1.md")


def test_real_evaluate_refuses_without_logged_unlock(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    cli = mp7()
    monkeypatch.setattr(cli, "real_ctx", _dummy)
    monkeypatch.setattr(cli, "check_all", lambda ctx: [{"id": "P7-G1", "status": "PASS", "requirement": "", "evidence": "", "critical": True}])

    def boom(*_a: object, **_k: object) -> None:
        raise cli.TestLockError("no logged test unlock")
    monkeypatch.setattr(cli, "require_logged_unlock", boom)
    assert cli.main(["evaluate"]) == 3
    assert "no logged test unlock" in capsys.readouterr().err


def test_real_stages_refuse_when_a_gate_fails(monkeypatch: pytest.MonkeyPatch) -> None:
    cli = mp7()
    monkeypatch.setattr(cli, "real_ctx", _dummy)
    monkeypatch.setattr(cli, "check_all", lambda ctx: [{"id": "P7-G4", "status": "FAIL", "requirement": "", "evidence": "", "critical": True}])
    for stage in ("freeze", "evaluate"):
        assert cli.main([stage]) == 3


def test_fixture_refuses_reports_dir() -> None:
    assert mp7().main(["fixture", "--out", str(ROOT / "reports" / "x")]) == 2


# ----------------------------------------------------------------------------- helpers
def test_conformal_offset_is_the_kth_order_statistic() -> None:
    s = np.arange(1, 20, dtype=float)                 # n = 19, alpha 0.1 -> k = ceil(20 * 0.9) = 18
    off, level = P7.conformal_offset(np.random.default_rng(0).permutation(s), 0.10)
    assert off == 18.0 and level == pytest.approx(18 / 19)
    assert P7.conformal_offset(np.arange(1, 10, dtype=float), 0.10)[0] == 9.0      # k = ceil(10 * 0.9) = 9 = n
    assert P7.conformal_offset(np.arange(1, 5, dtype=float), 0.10)[0] == 4.0       # k capped at n


def test_weighted_logistic_matches_the_unweighted_fit() -> None:
    rng = np.random.default_rng(1)
    x = rng.normal(size=4000)
    y = (rng.random(4000) < 1 / (1 + np.exp(-(0.3 + 0.8 * x)))).astype(float)
    a, b, _ = CB._logistic_1d(x, y)
    a2, b2 = P7.weighted_logistic(x, y, np.ones_like(x))
    assert a2 == pytest.approx(a, abs=1e-5) and b2 == pytest.approx(b, abs=1e-5)
    a3, b3 = P7.weighted_logistic(np.r_[x, x], np.r_[y, y], np.ones(2 * x.size))
    a4, b4 = P7.weighted_logistic(x, y, np.full(x.size, 2.0))
    assert a3 == pytest.approx(a4, abs=1e-8) and b3 == pytest.approx(b4, abs=1e-8)


def test_bootstrap_helpers() -> None:
    idx = P7.stationary_indices(50, 20, 200, 7)
    assert idx.shape == (200, 50) and idx.min() >= 0 and idx.max() < 50
    w = P7.date_weights(idx, 50)
    assert (w.sum(axis=1) == 50).all()
    assert P7.boot_p(np.array([1.0, 2.0, 3.0])) == 0.0
    assert P7.boot_p(np.array([-1.0, 1.0])) == 1.0
