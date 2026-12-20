"""End-to-end Phase 4 runner on the synthetic Phase 3 fixture: outputs, coverage, determinism, gating."""

from __future__ import annotations

import sys
from pathlib import Path

import polars as pl
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from phase4_support import build_phase3_fixture, mp4, run  # noqa: E402

from marketpulse.baselines import EVIDENCE_SYNTHETIC  # noqa: E402

TASKS = ("RANGE_CONT", "GAP_CONT", "RANGE_EVENT", "GAP_EVENT")


@pytest.fixture(scope="module")
def outputs(tmp_path_factory: pytest.TempPathFactory) -> tuple[Path, dict, Path]:  # type: ignore[type-arg]
    build = build_phase3_fixture(tmp_path_factory.mktemp("p3"))
    out = tmp_path_factory.mktemp("p4")
    return build, run(build, out), out


def test_all_tasks_and_models_present(outputs: tuple[Path, dict, Path]) -> None:  # type: ignore[type-arg]
    _, m, out = outputs
    models = {t: set(pl.read_parquet(out / "predictions" / f"{t}.parquet")["model"].unique()) for t in TASKS}
    cont = {"C0_persistence", "C1_mean_5", "C1_mean_20", "C1_mean_60", "C2_median_20", "C2_median_60",
            "C3_ewma_5", "C3_ewma_20", "C4_har_inspired", "C4_har_inspired_smearing"}
    assert models["RANGE_CONT"] == cont and models["GAP_CONT"] == cont
    assert models["RANGE_EVENT"] == models["GAP_EVENT"] == {"E0_trailing", "E0_smoothed", "E1_logistic"}
    for f in ("baseline_metrics_continuous.csv", "baseline_metrics_events.csv", "per_security_metrics.csv",
              "baseline_head_to_head_continuous.csv", "baseline_head_to_head_events.csv", "coverage_and_exclusions.csv",
              "forecast_errors_RANGE_CONT.parquet", "forecast_errors_GAP_CONT.parquet",
              "run_manifest.json", "diagnostics/fits.json", "diagnostics/reliability_tables.csv"):
        assert (out / f).is_file(), f


def test_every_output_is_stamped_synthetic(outputs: tuple[Path, dict, Path]) -> None:  # type: ignore[type-arg]
    _, m, out = outputs
    assert m["content"]["evidence_status"] == EVIDENCE_SYNTHETIC
    for p in list(out.glob("*.csv")) + list((out / "predictions").glob("*.parquet")):
        df = pl.read_csv(p) if p.suffix == ".csv" else pl.read_parquet(p)
        assert set(df["evidence_status"].unique()) == {EVIDENCE_SYNTHETIC}, p.name


def test_coverage_reconciles_with_views(outputs: tuple[Path, dict, Path]) -> None:  # type: ignore[type-arg]
    build, _, out = outputs
    cov = pl.read_csv(out / "coverage_and_exclusions.csv")
    for t in TASKS:
        preds = pl.read_parquet(out / "predictions" / f"{t}.parquet")
        n_view = preds["sample_id"].n_unique()
        for model, g in cov.filter(pl.col("task") == t).group_by("model"):
            assert g["len"].sum() == n_view, (t, model)   # forecast + every reason = all eligible samples
    ev = pl.read_csv(out / "baseline_metrics_events.csv")
    assert (ev.filter(pl.col("forecasts") > 0)["positives"] + ev.filter(pl.col("forecasts") > 0)["negatives"]
            == ev.filter(pl.col("forecasts") > 0)["forecasts"]).all()


def test_rerun_identical(outputs: tuple[Path, dict, Path], tmp_path: Path) -> None:  # type: ignore[type-arg]
    build, m, _ = outputs
    again = run(build, tmp_path)
    assert again["content_sha256"] == m["content_sha256"]
    assert again["content"]["output_logical_hashes"] == m["content"]["output_logical_hashes"]


def test_real_run_refuses_when_any_gate_blocked(capsys: pytest.CaptureFixture[str],
                                                monkeypatch: pytest.MonkeyPatch) -> None:
    # Force a blocked gate so this test never launches a real-data run, whatever the repository state.
    cli = mp4()
    blocked = [{"id": "G01", "requirement": "x", "status": "FAIL", "evidence": "forced", "critical": True}]
    monkeypatch.setattr(cli, "check_all", lambda **kw: blocked)
    assert cli.main(["run"]) == 3
    assert cli.main(["precheck"]) == 3
    assert '"status": "BLOCKED"' in capsys.readouterr().out


def test_fixture_outputs_refused_under_reports() -> None:
    cli = mp4()
    assert cli.main(["run", "--fixture", "--out", str(cli.ROOT / "reports" / "phase4_x"), "--dry-run"]) == 2
