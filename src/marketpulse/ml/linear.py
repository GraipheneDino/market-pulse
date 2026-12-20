"""M1 regularised linear models in NumPy (D-042 precedent; no scikit-learn).

Preprocessing is fitted on fit rows only: median imputation, a missing indicator where a column is
partly missing, standardisation, and constant columns dropped.

- Continuous (median-consistent for MAE): ridge on z = ln(y + eps), eps = the 1st percentile of
  positive fit-row targets (research plan §4, B5); forecast = max(exp(z_hat) - eps, 0), the median
  retransform (exact if the conditional distribution of z is symmetric).
- Events: L2-penalised logistic regression by Newton-Raphson (IRLS) on the mean log loss.
Penalties use the mean-loss scale and never touch the intercept.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

import numpy as np


@dataclass
class Prep:
    n_in: int
    medians: np.ndarray
    means: np.ndarray
    stds: np.ndarray
    keep: np.ndarray          # bool per input column (non-constant after imputation)
    miss_cols: np.ndarray     # indices of input columns that get a missing indicator


def fit_prep(X: np.ndarray) -> Prep:
    Xd = X.astype(np.float64)
    miss = np.isnan(Xd)
    with np.errstate(all="ignore"):
        med = np.nanmedian(Xd, axis=0)
    med = np.where(np.isfinite(med), med, 0.0)
    Xi = np.where(miss, med, Xd)
    mu, sd = Xi.mean(axis=0), Xi.std(axis=0)
    keep = sd > 0
    frac = miss.mean(axis=0)
    miss_cols = np.flatnonzero((frac > 0) & (frac < 1))
    return Prep(X.shape[1], med, mu, np.where(sd > 0, sd, 1.0), keep, miss_cols)


def transform(p: Prep, X: np.ndarray) -> np.ndarray:
    if X.shape[1] != p.n_in:
        raise ValueError("design width differs from the fitted preprocessing")
    Xd = X.astype(np.float64)
    miss = np.isnan(Xd)
    Z = (np.where(miss, p.medians, Xd) - p.means) / p.stds
    return np.column_stack([Z[:, p.keep], miss[:, p.miss_cols].astype(np.float64)])


def _with_intercept(Z: np.ndarray) -> np.ndarray:
    return np.column_stack([np.ones(Z.shape[0]), Z])


@dataclass
class RidgeFit:
    prep: Prep
    lam: float
    eps: float
    beta: np.ndarray
    n_train: int
    diagnostics: dict[str, Any] = field(default_factory=dict)


def ridge_eps(y: np.ndarray, quantile: float = 0.01) -> float:
    pos = y[np.isfinite(y) & (y > 0)]
    if pos.size == 0:
        raise ValueError("no positive training targets")
    return float(np.quantile(pos, quantile))


def fit_ridge(X: np.ndarray, y: np.ndarray, lam: float, eps_quantile: float = 0.01) -> RidgeFit:
    ok = np.isfinite(y)
    X, y = X[ok], y[ok]
    eps = ridge_eps(y, eps_quantile)
    prep = fit_prep(X)
    A = _with_intercept(transform(prep, X))
    z = np.log(y + eps)
    n = A.shape[0]
    pen = np.full(A.shape[1], lam)
    pen[0] = 0.0
    beta = np.linalg.solve(A.T @ A / n + np.diag(pen), A.T @ z / n)
    resid = z - A @ beta
    return RidgeFit(prep, lam, eps, beta, n, {"resid_sd": float(resid.std()), "z_mean": float(z.mean())})


def predict_ridge(fit: RidgeFit, X: np.ndarray) -> np.ndarray:
    zhat = _with_intercept(transform(fit.prep, X)) @ fit.beta
    return np.maximum(np.exp(zhat) - fit.eps, 0.0)


@dataclass
class LogitFit:
    prep: Prep
    lam: float
    beta: np.ndarray
    n_train: int
    converged: bool
    iterations: int
    diagnostics: dict[str, Any] = field(default_factory=dict)


def _sigmoid(z: np.ndarray) -> np.ndarray:
    return 1.0 / (1.0 + np.exp(-np.clip(z, -35.0, 35.0)))


def fit_logit(X: np.ndarray, y: np.ndarray, lam: float, max_iter: int = 100, tol: float = 1e-8) -> LogitFit:
    ok = np.isfinite(y)
    X, y = X[ok], y[ok]
    if y.min() == y.max():
        raise ValueError("one-class training labels")
    prep = fit_prep(X)
    A = _with_intercept(transform(prep, X))
    n = A.shape[0]
    pen = np.full(A.shape[1], lam)
    pen[0] = 0.0
    beta = np.zeros(A.shape[1])
    beta[0] = np.log(y.mean() / (1 - y.mean()))
    converged, it = False, 0
    for it in range(1, max_iter + 1):
        p = _sigmoid(A @ beta)
        g = A.T @ (p - y) / n + pen * beta
        H = (A * (p * (1 - p))[:, None]).T @ A / n + np.diag(pen)
        step = np.linalg.solve(H, g)
        beta -= step
        if np.max(np.abs(step)) < tol:
            converged = True
            break
    return LogitFit(prep, lam, beta, n, converged, it, {"train_prevalence": float(y.mean())})


def predict_logit(fit: LogitFit, X: np.ndarray) -> np.ndarray:
    return _sigmoid(_with_intercept(transform(fit.prep, X)) @ fit.beta)
