"""Phase 5 leakage suite (PHASE_5_SPECIFICATION §8) on the synthetic fixture.

- Truncation invariance: with the fitted model held fixed, predictions for origins <= T are
  identical whether the Phase 3 inputs stop at T or run to the end.
- Mutation check (a): a feature that peeks past the origin (a 3-session lead) breaks truncation
  invariance of the design matrix, and the suite detects it.
- Mutation check (b): fitting on test rows is refused by the fold / final-fit guards.
- Target exclusion: no label column can enter a design matrix.
"""

from __future__ import annotations

from datetime import date
from pathlib import Path

import numpy as np
import polars as pl
import pytest

from marketpulse.datasets import fixtures as fx
from marketpulse.datasets.contracts import Phase3Inputs
from marketpulse.datasets.pipeline import build_all
from marketpulse.ml import design as D
from marketpulse.ml import folds as FO
from marketpulse.ml import gbm as G
from marketpulse.ml.tasks import TASKS, load_view

SPLIT = {"id": "fixture-synthetic-split", "version": 1, "unassigned_label": "unassigned",
         "boundaries": {"train": {"start": "2021-06-01", "end": "2022-10-31", "status": "ACCEPTED"},
                        "validation": {"start": "2022-11-01", "end": "2022-12-30", "status": "ACCEPTED"},
                        "test": {"start": "2023-01-03", "end": "2023-04-03", "status": "ACCEPTED"}}}
T = date(2022, 12, 1)
pytest.importorskip("lightgbm")


@pytest.fixture(scope="module")
def builds(tmp_path_factory: pytest.TempPathFactory) -> dict[str, Path]:
    root = tmp_path_factory.mktemp("p5leak")
    bars, master, news, cov = fx.bars(), fx.security_master(), fx.news(), fx.coverage()
    build_all(Phase3Inputs.checked(bars, master, news, cov), root / "full", "leak", "fixture")
    stub = (bars.filter(pl.col("session_date") > T).sort("session_date").group_by("security_id").first()
            .select(bars.columns).with_columns(adjustment_verified=pl.lit(False)))
    tb = pl.concat([bars.filter(pl.col("session_date") <= T), stub])
    tn = news.filter(pl.col("source_date").is_null() | (pl.col("source_date") < T))
    build_all(Phase3Inputs.checked(tb, master, tn, cov), root / "trunc", "leak", "fixture")
    return {"full": root / "full", "trunc": root / "trunc"}


def _frame(build: Path, task_name: str) -> pl.DataFrame:
    task = TASKS[task_name]
    feats = pl.read_parquet(build / "features" / "market.parquet")
    return D.prepare(load_view(build, task, SPLIT, reveal_test=False), feats, task)


def _names(build: Path, task_name: str) -> list[str]:
    feats = pl.read_parquet(build / "features" / "market.parquet")
    return D.feature_names(TASKS[task_name], "F2", D.market_columns(feats))


def _fit(frame: pl.DataFrame, names: list[str], task_name: str) -> G.GbmResult:
    task = TASKS[task_name]
    y = frame[task.label].cast(pl.Float64).to_numpy()
    part = frame["partition"].to_numpy()
    m = FO.final_fit_mask(part) & np.isfinite(y)
    kind = task.kind
    params = G.params_for(kind, {"num_leaves": 7, "learning_rate": 0.1, "min_data_in_leaf": 5}, {}, 1, 1)
    return G.train(params, G.dataset(D.matrix(frame.filter(pl.Series(m)), names), y[m], 63), None, 30, None, kind)


def _peek(build: Path, frame: pl.DataFrame, name: str) -> pl.DataFrame:
    """Mutation: the target series 3 sessions AFTER the origin (look-ahead), joined at the origin."""
    f = (pl.read_parquet(build / "features" / "market.parquet").sort("security_id", "session_date")
         .with_columns(pl.col("intraday_log_range").shift(-3).over("security_id").fill_null(-1.0).alias(name))
         .select("security_id", pl.col("session_date").alias("forecast_origin_session"), name))
    return frame.join(f, on=["security_id", "forecast_origin_session"], how="left")


def _mismatches(builds: dict[str, Path], task_name: str, extra: str | None = None) -> tuple[int, int, int]:
    """(design-cell mismatches, prediction mismatches, rows) for origins before T, full vs truncated."""
    full, trunc = _frame(builds["full"], task_name), _frame(builds["trunc"], task_name)
    if extra is not None:
        full, trunc = _peek(builds["full"], full, extra), _peek(builds["trunc"], trunc, extra)
    names = _names(builds["full"], task_name) + ([extra] if extra else [])
    model = _fit(full, names, task_name)
    keep = full.filter(pl.col("forecast_origin_session") < T).select("sample_id")
    a = full.join(keep, on="sample_id").sort("sample_id")
    b = trunc.join(keep, on="sample_id").sort("sample_id")
    assert a["sample_id"].to_list() == b["sample_id"].to_list() and a.height > 50
    xa, xb = D.matrix(a, names), D.matrix(b, names)
    design_bad = int((~((xa == xb) | (np.isnan(xa) & np.isnan(xb)))).sum())
    pa = G.predict(model, xa, num_iteration=30)
    pb = G.predict(model, xb, num_iteration=30)
    return design_bad, int((~np.isclose(pa, pb, rtol=0, atol=0)).sum()), a.height


@pytest.mark.parametrize("task_name", ["RANGE_CONT", "GAP_CONT", "RANGE_EVENT", "GAP_EVENT"])
def test_predictions_invariant_to_truncation(builds: dict[str, Path], task_name: str) -> None:
    design_bad, pred_bad, n = _mismatches(builds, task_name)
    assert design_bad == 0, f"{design_bad} design cells changed when data after {T} was removed"
    assert pred_bad == 0, f"{pred_bad} of {n} predictions changed when data after {T} was removed"


def test_mutation_look_ahead_feature_is_detected(builds: dict[str, Path]) -> None:
    design_bad, _, _ = _mismatches(builds, "RANGE_CONT", extra="x_peek_3_sessions_ahead")
    assert design_bad > 0


def test_mutation_fitting_on_test_rows_is_refused() -> None:
    part = np.array(["train"] * 5 + ["test"] * 5)
    with pytest.raises(FO.FitIsolationError):
        FO.final_fit_mask(part, ("train", "test"))
    t = np.array([np.datetime64("2022-01-03") + i for i in range(10)])
    with pytest.raises(FO.FitIsolationError):
        FO.fold_masks(part, t, FO.Fold("X", ("train",), None, None, ("train", "test"), 0))


def test_label_columns_never_enter_design() -> None:
    with pytest.raises(D.DesignError):
        D.feature_names(TASKS["GAP_EVENT"], "F2", ["abs_overnight_gap", "y_gap_event"])
