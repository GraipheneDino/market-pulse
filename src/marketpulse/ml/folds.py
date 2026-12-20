"""Rolling-origin selection folds with an explicit embargo (PHASE_5_SPECIFICATION §6.1).

A fold evaluates on rows of `eval_partitions` whose target session lies in [eval_start, eval_end]
(or on the whole partition when no window is given). It fits on rows of `fit_partitions` whose
target session precedes the evaluation start by more than `embargo_sessions` sessions.
Fit isolation is asserted on every call.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import date
from typing import Any

import numpy as np


class FitIsolationError(AssertionError):
    pass


@dataclass(frozen=True)
class Fold:
    name: str
    eval_partitions: tuple[str, ...]
    eval_start: date | None
    eval_end: date | None
    fit_partitions: tuple[str, ...]
    embargo_sessions: int

    def as_dict(self) -> dict[str, Any]:
        d = asdict(self)
        d["eval_start"] = str(self.eval_start) if self.eval_start else None
        d["eval_end"] = str(self.eval_end) if self.eval_end else None
        return d


def make_folds(cfg: dict[str, Any]) -> list[Fold]:
    fit = tuple(cfg.get("fit_partitions", ["train"]))
    emb = int(cfg.get("embargo_sessions", 1))
    folds = [Fold(f"Y{y}", fit, date(int(y), 1, 1), date(int(y), 12, 31), fit, emb) for y in cfg.get("rolling_years", [])]
    for w in cfg.get("windows", []):
        folds.append(Fold(str(w["name"]), fit, date.fromisoformat(str(w["start"])), date.fromisoformat(str(w["end"])), fit, emb))
    if cfg.get("frozen_validation", True):
        folds.append(Fold("VAL", ("validation",), None, None, fit, emb))
    return folds


def check_fold_definition(fold: Fold) -> None:
    """Static guard: selection folds never fit on, or evaluate on, test rows; calibration rows are reserved
    for Phase 7 and never fitted on."""
    if "test" in fold.fit_partitions or "test" in fold.eval_partitions:
        raise FitIsolationError(f"fold {fold.name}: the test partition may not appear in a selection fold")
    if "calibration" in fold.fit_partitions:
        raise FitIsolationError(f"fold {fold.name}: calibration rows are reserved for Phase 7")


def fold_masks(partition: np.ndarray, target: np.ndarray, fold: Fold) -> tuple[np.ndarray, np.ndarray]:
    """Boolean masks (fit, eval). `target` is a datetime64[D] array, `partition` a string array."""
    check_fold_definition(fold)
    t = target.astype("datetime64[D]")
    ev = np.isin(partition, fold.eval_partitions)
    if fold.eval_start is not None:
        ev &= t >= np.datetime64(fold.eval_start)
    if fold.eval_end is not None:
        ev &= t <= np.datetime64(fold.eval_end)
    if not ev.any():
        raise FitIsolationError(f"fold {fold.name}: no evaluation rows")
    first_eval = t[ev].min()
    prior = np.unique(t[t < first_eval])
    cutoff = prior[-fold.embargo_sessions] if fold.embargo_sessions and prior.size >= fold.embargo_sessions else first_eval
    fit = np.isin(partition, fold.fit_partitions) & (t < cutoff)
    check_isolation(partition, t, fit, ev, fold)
    return fit, ev


def check_isolation(partition: np.ndarray, t: np.ndarray, fit: np.ndarray, ev: np.ndarray, fold: Fold) -> None:
    if not fit.any():
        raise FitIsolationError(f"fold {fold.name}: no fit rows")
    bad = set(np.unique(partition[fit]).tolist()) - set(fold.fit_partitions)
    if bad:
        raise FitIsolationError(f"fold {fold.name}: fit rows from forbidden partitions {bad}")
    if "test" in set(np.unique(partition[fit]).tolist()) or "test" in set(np.unique(partition[ev]).tolist()):
        raise FitIsolationError(f"fold {fold.name}: test-partition rows in a selection fold")
    if t[fit].max() >= t[ev].min():
        raise FitIsolationError(f"fold {fold.name}: fit rows not strictly before the evaluation window")
    if (fit & ev).any():
        raise FitIsolationError(f"fold {fold.name}: fit and evaluation rows overlap")


def final_fit_mask(partition: np.ndarray, fit_partitions: tuple[str, ...] = ("train",)) -> np.ndarray:
    m = np.isin(partition, fit_partitions)
    if "test" in fit_partitions or "calibration" in fit_partitions:
        raise FitIsolationError("final fits may not use calibration or test rows (Phase 5 §12)")
    return m
