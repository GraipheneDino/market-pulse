"""M2 LightGBM wrappers (D-049). Deterministic: fixed seed, fixed thread count, `deterministic=True`,
`force_row_wise=True`. Continuous tasks use `objective=l1` (median-consistent with MAE); events
use `binary` with early stopping on the Brier score; q90 uses `objective=quantile, alpha=0.9`."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import numpy as np

try:  # LightGBM is an optional dependency ([ml] extra); import errors surface when a model is fitted
    import lightgbm as lgb
except ImportError:  # pragma: no cover
    lgb = None


def _require() -> Any:
    if lgb is None:
        raise RuntimeError("lightgbm is not installed in this environment (D-049)")
    return lgb


def brier_feval(preds: np.ndarray, data: Any) -> tuple[str, float, bool]:
    y = data.get_label()
    return "brier", float(np.mean((preds - y) ** 2)), False


def params_for(kind: str, config: dict[str, Any], fixed: dict[str, Any], seed: int, threads: int,
               alpha: float | None = None) -> dict[str, Any]:
    p: dict[str, Any] = {"verbosity": -1, "deterministic": True, "force_row_wise": True, "num_threads": threads,
                         "seed": seed, "bagging_seed": seed, "feature_fraction_seed": seed, "data_random_seed": seed,
                         "bagging_fraction": 1.0, "bagging_freq": 0}
    p.update({k: v for k, v in fixed.items() if k not in ("max_bin",)})
    p.update(config)
    if kind == "continuous":
        p.update(objective="l1", metric="l1")
    elif kind == "event":
        p.update(objective="binary", metric="None")
    elif kind == "quantile":
        p.update(objective="quantile", alpha=float(alpha if alpha is not None else 0.9), metric="quantile")
    else:
        raise ValueError(kind)
    return p


def dataset(X: np.ndarray, y: np.ndarray, max_bin: int, reference: Any = None) -> Any:
    L = _require()
    return L.Dataset(X, label=y, reference=reference, free_raw_data=False,
                     params={"max_bin": max_bin, "feature_pre_filter": False, "verbosity": -1})


@dataclass
class GbmResult:
    booster: Any
    best_iteration: int
    best_score: float
    rounds_trained: int


def train(params: dict[str, Any], dtrain: Any, deval: Any | None, max_rounds: int, early_stopping: int | None,
          kind: str) -> GbmResult:
    L = _require()
    callbacks: list[Any] = []
    feval = brier_feval if kind == "event" else None
    if deval is not None and early_stopping:
        callbacks.append(L.early_stopping(early_stopping, first_metric_only=True, verbose=False))
    booster = L.train(params, dtrain, num_boost_round=max_rounds, valid_sets=[deval] if deval is not None else None,
                      valid_names=["eval"] if deval is not None else None, feval=feval, callbacks=callbacks)
    if deval is not None:
        best_it = int(booster.best_iteration or booster.current_iteration())
        scores = booster.best_score.get("eval", {})
        best = float(next(iter(scores.values()))) if scores else float("nan")
    else:
        best_it, best = booster.current_iteration(), float("nan")
    return GbmResult(booster, best_it, best, booster.current_iteration())


def predict(res: GbmResult | Any, X: np.ndarray, num_iteration: int | None = None) -> np.ndarray:
    b = res.booster if isinstance(res, GbmResult) else res
    it = num_iteration if num_iteration is not None else (res.best_iteration if isinstance(res, GbmResult) else None)
    return np.asarray(b.predict(X, num_iteration=it), dtype=np.float64)
