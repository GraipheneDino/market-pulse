"""Continuous-target baselines C0-C4 (range and gap separately).

Every forecast row: sample_id, model, yhat (>= 0 or null), reason (null when a forecast exists).
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Any

import numpy as np
import polars as pl

from marketpulse.baselines.history import ewma_at_origins, har_regressors

REASON_NO_HISTORY = "insufficient_history"
REASON_ORIGIN_MISSING = "origin_value_missing"


def _out(df: pl.DataFrame, model: str, yhat: pl.Expr, missing_reason: str) -> pl.DataFrame:
    return df.select("sample_id", pl.lit(model).alias("model"), yhat.alias("yhat")).with_columns(
        reason=pl.when(pl.col("yhat").is_null() | ~pl.col("yhat").is_finite()).then(pl.lit(missing_reason)),
        yhat=pl.when(pl.col("yhat").is_finite()).then(pl.col("yhat")))


def c0_persistence(view_with_feats: pl.DataFrame, origin_value: str) -> pl.DataFrame:
    """yhat = y_t, the target-series value at the origin session; null if invalid (no forward fill)."""
    return _out(view_with_feats, "C0_persistence", pl.col(origin_value), REASON_ORIGIN_MISSING)


def c1_trailing_mean(view_with_feats: pl.DataFrame, stat_prefix: str, w: int) -> pl.DataFrame:
    return _out(view_with_feats, f"C1_mean_{w}", pl.col(f"{stat_prefix}_mean_{w}"), REASON_NO_HISTORY)


def c2_trailing_median(view_with_feats: pl.DataFrame, stat_prefix: str, w: int) -> pl.DataFrame:
    return _out(view_with_feats, f"C2_median_{w}", pl.col(f"{stat_prefix}_median_{w}"), REASON_NO_HISTORY)


def c3_ewma(view: pl.DataFrame, feats: pl.DataFrame, origin_value: str, span: int) -> pl.DataFrame:
    e = ewma_at_origins(view, feats, origin_value, span)
    return _out(view.select("sample_id").join(e.select("sample_id", "ewma"), on="sample_id", how="left"),
                f"C3_ewma_{span}", pl.col("ewma"), REASON_NO_HISTORY)


# ---------------- C4 HAR-inspired range/gap regression (NOT HAR-RV) ----------------

REGRESSORS = ("z_t", "z_mean_5", "z_mean_22")


class FitError(RuntimeError):
    def __init__(self, reason: str, detail: str = "") -> None:
        super().__init__(f"{reason}: {detail}")
        self.reason = reason


@dataclass
class HarFit:
    eps: float
    beta: list[float]
    smearing: float
    n_train: int
    condition_number: float
    rank: int
    train_partitions: list[str]
    train_target_session_max: str
    diagnostics: dict[str, Any] = field(default_factory=dict)


def har_eps(train_labels: np.ndarray, rule_fraction: float = 0.5) -> float:
    pos = train_labels[np.isfinite(train_labels) & (train_labels > 0)]
    if pos.size == 0:
        raise FitError("all_missing", "no positive training labels to set eps")
    return float(rule_fraction * pos.min())


def fit_c4(view: pl.DataFrame, feats: pl.DataFrame, origin_value: str, label: str,
           fit_partitions: list[str], max_condition_number: float = 1e10) -> HarFit:
    """Pooled OLS on training rows ONLY (partition in fit_partitions, label and regressors non-null)."""
    tr = view.filter(pl.col("partition").is_in(fit_partitions) & pl.col(label).is_not_null())
    if tr.height == 0:
        raise FitError("empty_training", "no training rows")
    bad = set(tr["partition"].unique().to_list()) - set(fit_partitions)
    if bad:
        raise FitError("partition_violation", str(bad))
    eps = har_eps(tr[label].to_numpy().astype(float))
    reg = har_regressors(tr, feats, origin_value, eps)
    d = tr.select("sample_id", label, "target_session").join(reg.select("sample_id", *REGRESSORS), on="sample_id")
    d = d.drop_nulls([label, *REGRESSORS])
    if d.height < len(REGRESSORS) + 2:
        raise FitError(REASON_NO_HISTORY, f"{d.height} complete training rows")
    X = np.column_stack([np.ones(d.height)] + [d[c].to_numpy() for c in REGRESSORS])
    y = np.log(d[label].to_numpy() + eps)
    rank = int(np.linalg.matrix_rank(X))
    cond = float(np.linalg.cond(X))
    if rank < X.shape[1] or not math.isfinite(cond) or cond > max_condition_number:
        raise FitError("singular_design", f"rank={rank} cond={cond:.3g}")
    beta, *_ = np.linalg.lstsq(X, y, rcond=None)
    resid = y - X @ beta
    return HarFit(eps=eps, beta=[float(b) for b in beta], smearing=float(np.mean(np.exp(resid))),
                  n_train=d.height, condition_number=cond, rank=rank, train_partitions=list(fit_partitions),
                  train_target_session_max=str(d["target_session"].max()),
                  diagnostics={"resid_std": float(resid.std(ddof=X.shape[1]))})


def predict_c4(view: pl.DataFrame, feats: pl.DataFrame, origin_value: str, fit: HarFit,
               retransform: str = "median") -> tuple[pl.DataFrame, int]:
    """Return forecasts and the number of negative values clipped to 0."""
    reg = har_regressors(view, feats, origin_value, fit.eps)
    d = view.select("sample_id").join(reg.select("sample_id", *REGRESSORS), on="sample_id", how="left")
    b = fit.beta
    zhat = b[0] + b[1] * pl.col("z_t") + b[2] * pl.col("z_mean_5") + b[3] * pl.col("z_mean_22")
    factor = fit.smearing if retransform == "smearing" else 1.0
    raw = zhat.exp() * factor - fit.eps
    d = d.with_columns(raw=raw)
    clipped = int(d.filter(pl.col("raw") < 0).height)
    name = "C4_har_inspired" + ("" if retransform == "median" else f"_{retransform}")
    out = _out(d, name, pl.when(pl.col("raw") < 0).then(0.0).otherwise(pl.col("raw")), REASON_NO_HISTORY)
    return out, clipped
