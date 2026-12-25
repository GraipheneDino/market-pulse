"""Phase 5 end-to-end on the synthetic fixture: stages, stamping, determinism and the test lock."""

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path
from types import ModuleType

import polars as pl
import pytest

ROOT = Path(__file__).resolve().parents[2]
pytest.importorskip("lightgbm")


def mp5() -> ModuleType:
    spec = importlib.util.spec_from_file_location("mp5_cli", ROOT / "scripts" / "phase5" / "mp5.py")
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    sys.modules["mp5_cli"] = mod
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture(scope="module")
def runs(tmp_path_factory: pytest.TempPathFactory) -> tuple[dict, dict, Path]:
    cli = mp5()
    a_dir, b_dir = tmp_path_factory.mktemp("p5a"), tmp_path_factory.mktemp("p5b")
    return cli.run_fixture(a_dir), cli.run_fixture(b_dir), a_dir


def test_fixture_pipeline_outputs_and_stamp(runs: tuple[dict, dict, Path]) -> None:
    a, _, out = runs
    assert a["evidence_status"].startswith("SYNTHETIC")
    assert set(a["selected"]) == {"RANGE_CONT", "GAP_CONT", "RANGE_EVENT", "GAP_EVENT"}
    for t in a["evaluate"].values():
        assert t["verdict"] in {"improvement", "worse", "equivalent_within_delta", "inconclusive"}
    p = pl.read_parquet(out / "data" / "predictions" / "RANGE_CONT.parquet")
    assert set(p["evidence_status"].unique().to_list()) == {"SYNTHETIC - NOT PERFORMANCE EVIDENCE"}
    assert any(m.endswith("_q90") for m in p["model"].unique().to_list())
    assert (p["value"] >= 0).all()
    e = pl.read_parquet(out / "data" / "predictions" / "GAP_EVENT.parquet")
    assert ((e["value"] > 0) & (e["value"] < 1)).all()
    freeze = json.loads((out / "reports" / "freeze.json").read_text(encoding="utf-8"))
    assert {"precision_rule", "validation_primary_comparison"} <= set(freeze["tasks"]["GAP_CONT"])
    assert freeze["regime_cutpoints"]["fit_partition"] == "train"
    q90 = pl.read_csv(out / "reports" / "test" / "q90.csv")          # D-057: never Q0 against itself
    assert (q90["model"] != q90["reference"]).all()
    assert not any(m.startswith("Q0") for m in q90["model"].to_list())


def test_ml_q90_model_excludes_q0() -> None:
    from marketpulse.ml.phase5 import ml_q90_model
    assert ml_q90_model(["C3_ewma_5", "M2_F2", "M2_F2_q90", "Q0_trailing252_q90"]) == "M2_F2_q90"
    assert ml_q90_model(["Q0_trailing252_q90", "M2_F2_q90"]) == "M2_F2_q90"
    assert ml_q90_model(["Q0_trailing252_q90", "M2_F2"]) is None


def test_fixture_runs_are_deterministic(runs: tuple[dict, dict, Path]) -> None:
    a, b, _ = runs
    assert a["predictions"] == b["predictions"]
    assert a["selected"] == b["selected"]


def test_selection_never_reads_test_rows(runs: tuple[dict, dict, Path]) -> None:
    _, _, out = runs
    folds = pl.read_csv(out / "reports" / "selection_folds.csv")
    assert set(folds["fold"].unique().to_list()) == {"W1", "W2", "VAL"}
    man = json.loads((out / "reports" / "select_manifest.json").read_text(encoding="utf-8"))
    assert all("test" not in f["eval_partitions"] and "test" not in f["fit_partitions"] for f in man["folds"])


def test_real_evaluate_refuses_without_logged_unlock(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    cli = mp5()
    ready = [{"id": "P5-G1", "requirement": "x", "status": "PASS", "evidence": "", "critical": True}]
    monkeypatch.setattr(cli, "check_all", lambda spec: ready)

    def boom(*_a: object, **_k: object) -> None:
        raise cli.TestLockError("no logged test unlock")
    monkeypatch.setattr(cli, "require_logged_unlock", boom)
    assert cli.main(["evaluate"]) == 3
    assert "no logged test unlock" in capsys.readouterr().err


def test_real_stages_refuse_when_a_gate_fails(monkeypatch: pytest.MonkeyPatch) -> None:
    cli = mp5()
    blocked = [{"id": "P5-G6", "requirement": "x", "status": "FAIL", "evidence": "forced", "critical": True}]
    monkeypatch.setattr(cli, "check_all", lambda spec: blocked)
    for stage in ("select", "fit", "freeze", "evaluate"):
        assert cli.main([stage]) == 3


def test_fixture_refuses_reports_dir() -> None:
    assert mp5().main(["fixture", "--out", str(ROOT / "reports" / "x")]) == 2
