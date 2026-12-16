"""Phase 4 chronology / leakage: test-period mutations must not change earlier forecasts or fitted
parameters; fits never see validation/test rows; targets never enter predictor matrices."""

from __future__ import annotations

import json
import shutil
import sys
from datetime import date
from pathlib import Path

import polars as pl
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from phase4_support import build_phase3_fixture, mp4, run  # noqa: E402

from marketpulse.core.config import load_config  # noqa: E402

TEST_START = date.fromisoformat(mp4().FIXTURE_SPLIT["boundaries"]["test"]["start"])
TASKS = ("RANGE_CONT", "GAP_CONT", "RANGE_EVENT", "GAP_EVENT")


def _poison(build: Path, dst: Path) -> Path:
    shutil.copytree(build, dst)
    m = pl.read_parquet(dst / "features" / "market.parquet")
    num = [c for c, t in m.schema.items() if t == pl.Float64]
    m.with_columns([pl.when(pl.col("session_date") >= TEST_START).then(pl.col(c) * 50 + 3).otherwise(pl.col(c)).alias(c)
                    for c in num]).write_parquet(dst / "features" / "market.parquet")
    for p in (dst / "datasets").rglob("market_only.parquet"):
        v = pl.read_parquet(p)
        ycols = [c for c in v.columns if c.startswith("y_")]
        exprs = []
        for c in ycols:
            poisoned = (~pl.col(c)) if v.schema[c] == pl.Boolean else pl.col(c) * 40 + 1
            exprs.append(pl.when(pl.col("target_session") >= TEST_START).then(poisoned).otherwise(pl.col(c)).alias(c))
        v.with_columns(exprs).write_parquet(p)
    return dst


@pytest.fixture(scope="module")
def runs(tmp_path_factory: pytest.TempPathFactory) -> tuple[Path, Path]:
    build = build_phase3_fixture(tmp_path_factory.mktemp("p3"))
    a, b = tmp_path_factory.mktemp("clean"), tmp_path_factory.mktemp("poisoned")
    run(build, a)
    run(_poison(build, tmp_path_factory.mktemp("x") / "b"), b)
    return a, b


@pytest.mark.parametrize("task", TASKS)
def test_test_period_mutation_leaves_earlier_forecasts_unchanged(runs: tuple[Path, Path], task: str) -> None:
    a, b = runs
    col = "yhat" if "CONT" in task else "p"
    pa = pl.read_parquet(a / "predictions" / f"{task}.parquet").filter(pl.col("target_session") < TEST_START)
    pb = pl.read_parquet(b / "predictions" / f"{task}.parquet").filter(pl.col("target_session") < TEST_START)
    assert pa.height > 0
    assert pa.select("sample_id", "model", col, "reason").sort("model", "sample_id").equals(
        pb.select("sample_id", "model", col, "reason").sort("model", "sample_id"))


def test_fitted_parameters_unchanged_by_test_period(runs: tuple[Path, Path]) -> None:
    a, b = runs
    fa = json.loads((a / "diagnostics" / "fits.json").read_text())
    fb = json.loads((b / "diagnostics" / "fits.json").read_text())
    assert fa == fb
    assert any("beta" in v[0] for k, v in fa.items() if not k.endswith(":schedule"))


def test_fits_never_use_validation_or_test_rows(runs: tuple[Path, Path]) -> None:
    a, _ = runs
    fits = json.loads((a / "diagnostics" / "fits.json").read_text())
    split = mp4().FIXTURE_SPLIT["boundaries"]
    for k, v in fits.items():
        if k.endswith(":C4_har_inspired"):
            assert v[0]["train_partitions"] == ["train"]
            assert v[0]["train_target_session_max"] <= split["train"]["end"]


def test_target_never_in_predictor_matrix() -> None:
    cfg = load_config("configs/baselines/baselines_v1.yaml").data
    labels = set(cfg["events"]["label"].values()) | {s["label"] for s in cfg["continuous"]["series"].values()}
    for spec in cfg["events"]["E1"]["features"].values():
        assert not ({f["num"] for f in spec} | {f["den"] for f in spec if f["den"]}) & labels
    assert not {s["origin_value"] for s in cfg["continuous"]["series"].values()} & labels


def test_forecast_rows_respect_chronology_and_partitions(runs: tuple[Path, Path]) -> None:
    a, _ = runs
    for t in TASKS:
        p = pl.read_parquet(a / "predictions" / f"{t}.parquet")
        assert (p["forecast_origin_session"] < p["target_session"]).all()
        assert p.group_by("target_session").agg(pl.col("partition").n_unique())["partition"].max() == 1
