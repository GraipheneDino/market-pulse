"""Event-probability baselines E0 (historical frequency) and E1 (L2 logistic regression, IRLS).

E0 availability: the label of a sample with origin s concerns target session s+1; it is known
at that session's close, so a forecast at origin t may use labels with target_session <= t.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

import numpy as np
import polars as pl

from marketpulse.baselines.continuous import FitError


def e0_frequency(view: pl.DataFrame, label: str, window: int, min_n: int, alpha: float, beta: float,
                 smoothed_min_n: int = 0) -> pl.DataFrame:
    """Trailing (raw) and Beta-Binomial smoothed event frequency from labels known at each origin."""
    rows = []
    for (sec,), g in view.sort("forecast_origin_session").group_by(["security_id"], maintain_order=True):
        known = g.filter(pl.col(label).is_not_null()).sort("target_session")
        tgt = known["target_session"].to_numpy()
        y = known[label].cast(pl.Int64).to_numpy()
        cum = np.concatenate([[0], np.cumsum(y)])
        origins = g["forecast_origin_session"].to_numpy()
        k = np.searchsorted(tgt, origins, side="right")          # labels with target_session <= origin
        lo = np.maximum(0, k - window)
        n = k - lo
        n1 = cum[k] - cum[lo]
        raw = np.where(n >= min_n, n1 / np.maximum(n, 1), np.nan)
        sm = np.where(n >= smoothed_min_n, (n1 + alpha) / (n + alpha + beta), np.nan)
        rows.append(pl.DataFrame({"sample_id": g["sample_id"], "e0_n": n, "e0_n1": n1, "E0_trailing": raw,
                                  "E0_smoothed": sm}))
    wide = pl.concat(rows).with_columns(pl.col("E0_trailing", "E0_smoothed").fill_nan(None))
    out = []
    for model in ("E0_trailing", "E0_smoothed"):
        out.append(wide.select("sample_id", pl.lit(model).alias("model"), pl.col(model).alias("p"),
                               pl.when(pl.col(model).is_null()).then(pl.lit("insufficient_history"))
                               .alias("reason")))
    return pl.concat(out)


@dataclass
class LogitFit:
    features: list[str]
    columns: list[str]            # design columns after dropping constant ones (excluding intercept)
    medians: dict[str, float]
    means: dict[str, float]
    stds: dict[str, float]
    beta: list[float]             # intercept first
    converged: bool
    iterations: int
    n_train: int
    n_pos: int
    separation_suspected: bool
    diagnostics: dict[str, Any] = field(default_factory=dict)


def build_features(df: pl.DataFrame, spec: list[dict[str, Any]]) -> pl.DataFrame:
    exprs = []
    for f in spec:
        num = pl.col(f["num"])
        e = num if not f.get("den") else pl.when(pl.col(f["den"]) > 0).then(num / pl.col(f["den"]))
        exprs.append(pl.when(e.is_finite()).then(e).alias(f["name"]))
    return df.select("sample_id", *exprs)


def _design(feat: pl.DataFrame, fit: LogitFit) -> np.ndarray:
    cols = []
    for name in fit.features:
        x = feat[name].to_numpy().astype(float)
        miss = np.isnan(x)
        x = np.where(miss, fit.medians[name], x)
        if name in fit.means:
            cols.append((x - fit.means[name]) / fit.stds[name])
        if f"{name}__missing" in fit.columns:
            cols.append(miss.astype(float))
    return np.column_stack([np.ones(feat.height)] + cols) if cols else np.ones((feat.height, 1))


def fit_e1(train_feat: pl.DataFrame, y: np.ndarray, C: float, max_iter: int, tol: float,
           sep_limit: float) -> LogitFit:
    names = [c for c in train_feat.columns if c != "sample_id"]
    n = train_feat.height
    if n == 0:
        raise FitError("empty_training")
    if y.min() == y.max():
        raise FitError("one_class_training", f"all labels = {int(y[0])}")
    medians, means, stds, cols = {}, {}, {}, []
    for c in names:
        x = train_feat[c].to_numpy().astype(float)
        miss = np.isnan(x)
        if miss.all():
            raise FitError("all_missing", c)
        medians[c] = float(np.nanmedian(x))
        xf = np.where(miss, medians[c], x)
        if xf.std() > 0:
            means[c], stds[c] = float(xf.mean()), float(xf.std())
            cols.append(c)
        if 0 < miss.sum() < n:
            cols.append(f"{c}__missing")
    fit = LogitFit(names, cols, medians, means, stds, [], False, 0, n, int(y.sum()), False)
    X = _design(train_feat, fit)
    lam = 1.0 / C
    pen = np.full(X.shape[1], lam)
    pen[0] = 0.0                                   # intercept is not penalised
    b = np.zeros(X.shape[1])
    for it in range(1, max_iter + 1):
        p = 1.0 / (1.0 + np.exp(-(X @ b)))
        g = X.T @ (p - y) + pen * b
        H = (X * (p * (1 - p))[:, None]).T @ X + np.diag(pen)
        step = np.linalg.solve(H, g)
        b = b - step
        if np.max(np.abs(step)) < tol:
            fit.converged = True
            break
    fit.iterations = it
    fit.beta = [float(v) for v in b]
    fit.separation_suspected = bool(np.max(np.abs(b[1:])) > sep_limit) if b.size > 1 else False
    p = 1.0 / (1.0 + np.exp(-(X @ b)))
    fit.diagnostics = {"grad_norm": float(np.linalg.norm(X.T @ (p - y) + pen * b)),
                       "train_prevalence": float(y.mean())}
    return fit


def predict_e1(feat: pl.DataFrame, fit: LogitFit) -> pl.DataFrame:
    p = 1.0 / (1.0 + np.exp(-(_design(feat, fit) @ np.asarray(fit.beta))))
    return pl.DataFrame({"sample_id": feat["sample_id"], "model": "E1_logistic", "p": p,
                         "reason": [None] * feat.height}, schema_overrides={"reason": pl.Utf8})
