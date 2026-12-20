"""Probability calibration and diagnostics (Phase 7, D-028). NumPy only.

Static calibrators (Platt, isotonic) are fitted on the calibration partition only and applied
unchanged to later rows. The online Platt variant refits using only outcomes whose target session
precedes the forecast's origin (research plan §8, H5).
"""

from __future__ import annotations

import math
from dataclasses import asdict, dataclass
from datetime import date
from typing import Any

import numpy as np

EPS = 1e-6


def logit(p: np.ndarray) -> np.ndarray:
    q = np.clip(np.asarray(p, dtype=float), EPS, 1 - EPS)
    return np.log(q / (1 - q))


def sigmoid(z: np.ndarray) -> np.ndarray:
    return 1.0 / (1.0 + np.exp(-np.asarray(z, dtype=float)))


def _logistic_1d(x: np.ndarray, y: np.ndarray, l2: float = 1e-6, max_iter: int = 100, tol: float = 1e-10
                 ) -> tuple[float, float, bool]:
    """Unpenalised (tiny ridge for stability) logistic regression y ~ a + b x by Newton-Raphson."""
    X = np.column_stack([np.ones_like(x), x])
    beta = np.zeros(2)
    pen = np.array([0.0, l2])
    converged = False
    for _ in range(max_iter):
        p = sigmoid(X @ beta)
        g = X.T @ (p - y) + pen * beta
        H = (X * (p * (1 - p))[:, None]).T @ X + np.diag(pen)
        step = np.linalg.solve(H, g)
        beta -= step
        if np.max(np.abs(step)) < tol:
            converged = True
            break
    return float(beta[0]), float(beta[1]), converged


# --------------------------------------------------------------------------- Platt
@dataclass
class PlattFit:
    a: float
    b: float
    n: int
    converged: bool
    fit_first: str
    fit_last: str

    def as_dict(self) -> dict[str, Any]:
        return asdict(self)


def fit_platt(p: np.ndarray, y: np.ndarray, first: str = "", last: str = "") -> PlattFit:
    a, b, ok = _logistic_1d(logit(p), np.asarray(y, dtype=float))
    return PlattFit(a, b, int(np.asarray(y).size), ok, first, last)


def apply_platt(fit: PlattFit, p: np.ndarray) -> np.ndarray:
    return sigmoid(fit.a + fit.b * logit(p))


# --------------------------------------------------------------------------- isotonic (PAV)
@dataclass
class IsotonicFit:
    x: list[float]          # block upper edges of the score (sorted)
    y: list[float]          # fitted, non-decreasing values per block
    n: int
    fit_first: str
    fit_last: str


def fit_isotonic(p: np.ndarray, y: np.ndarray, first: str = "", last: str = "") -> IsotonicFit:
    """Pool-adjacent-violators on (p, y) with equal weights; ties in p are pooled first."""
    order = np.argsort(p, kind="mergesort")
    ps, ys = np.asarray(p, dtype=float)[order], np.asarray(y, dtype=float)[order]
    # pool exact ties of the score so the step function is well defined
    uniq, start = np.unique(ps, return_index=True)
    sums = np.add.reduceat(ys, start)
    cnts = np.diff(np.r_[start, ps.size]).astype(float)
    vals, wts, xs = [], [], []
    for u, s, c in zip(uniq, sums, cnts):
        vals.append(s / c)
        wts.append(c)
        xs.append(u)
        while len(vals) > 1 and vals[-2] > vals[-1]:
            v2, w2, x2 = vals.pop(), wts.pop(), xs.pop()
            v1, w1 = vals.pop(), wts.pop()
            xs.pop()
            vals.append((v1 * w1 + v2 * w2) / (w1 + w2))
            wts.append(w1 + w2)
            xs.append(x2)
    return IsotonicFit([float(v) for v in xs], [float(v) for v in vals], int(ps.size), first, last)


def apply_isotonic(fit: IsotonicFit, p: np.ndarray) -> np.ndarray:
    """Step function: a score maps to the first block whose upper edge is >= the score (clamped at
    the ends). Outputs are clipped to [EPS, 1 - EPS] so log loss stays finite."""
    edges = np.asarray(fit.x)
    idx = np.clip(np.searchsorted(edges, np.asarray(p, dtype=float), side="left"), 0, edges.size - 1)
    return np.clip(np.asarray(fit.y)[idx], EPS, 1 - EPS)


# --------------------------------------------------------------------------- online Platt (H5)
def online_platt(p: np.ndarray, y: np.ndarray, origin: np.ndarray, target: np.ndarray,
                 init_p: np.ndarray, init_y: np.ndarray, refit_every: int = 21,
                 window: int | None = None) -> tuple[np.ndarray, list[dict[str, Any]]]:
    """Sequential Platt recalibration through the evaluation period.

    Rows are forecasts with an origin session and a target session. The calibrator applied to a
    forecast with origin t was fitted on the initial (calibration-partition) rows plus evaluation
    rows whose **target session <= t**, i.e. outcomes known at the cutoff of t. Refits happen every
    `refit_every` distinct origin sessions. `window` (in rows, most recent first) bounds the fit.
    """
    p, y = np.asarray(p, dtype=float), np.asarray(y, dtype=float)
    out = np.empty_like(p)
    origins = np.unique(origin)
    log: list[dict[str, Any]] = []
    tgt_order = np.argsort(target, kind="mergesort")
    tgt_sorted = target[tgt_order]
    fit: PlattFit | None = None
    for i, o in enumerate(origins):
        if fit is None or i % refit_every == 0:
            k = int(np.searchsorted(tgt_sorted, o, side="right"))     # outcomes known at cutoff(o)
            known = tgt_order[:k]
            fp, fy = np.r_[init_p, p[known]], np.r_[init_y, y[known]]
            if window is not None and fp.size > window:
                fp, fy = fp[-window:], fy[-window:]
            fit = fit_platt(fp, fy)
            log.append({"origin": str(o), "n_fit": int(fp.size), "n_eval_outcomes": int(k), "a": fit.a, "b": fit.b,
                        "max_target_used": str(tgt_sorted[k - 1]) if k else None})
        m = origin == o
        out[m] = apply_platt(fit, p[m])
    return out, log


# --------------------------------------------------------------------------- diagnostics
def calibration_slope_intercept(p: np.ndarray, y: np.ndarray) -> dict[str, float]:
    """Logistic recalibration y ~ a + b logit(p): slope b (ideal 1) and intercept a (ideal 0), plus
    calibration-in-the-large: intercept with the slope fixed at 1."""
    lp = logit(p)
    a, b, ok = _logistic_1d(lp, np.asarray(y, dtype=float))
    # calibration-in-the-large: offset model y ~ a0 + 1*logit(p)
    a0 = 0.0
    yy = np.asarray(y, dtype=float)
    for _ in range(100):
        q = sigmoid(a0 + lp)
        step = float((q - yy).sum()) / max(float((q * (1 - q)).sum()), 1e-12)
        a0 -= step
        if abs(step) < 1e-12:
            break
    return {"slope": b, "intercept": a, "intercept_slope_fixed_1": a0, "converged": float(ok)}


def equal_mass_bins(p: np.ndarray, y: np.ndarray, bins: int = 10) -> list[dict[str, float]]:
    order = np.argsort(p, kind="mergesort")
    out = []
    for k, idx in enumerate(np.array_split(order, min(bins, max(1, p.size)))):
        if idx.size:
            out.append({"bin": k, "n": int(idx.size), "mean_p": float(p[idx].mean()), "event_rate": float(y[idx].mean()),
                        "p_min": float(p[idx].min()), "p_max": float(p[idx].max())})
    return out


def ece(p: np.ndarray, y: np.ndarray, bins: int = 10) -> float:
    """Expected calibration error over equal-mass bins: sum_k (n_k / n) |mean_p_k - event_rate_k|."""
    n = p.size
    return float(sum(b["n"] / n * abs(b["mean_p"] - b["event_rate"]) for b in equal_mass_bins(p, y, bins))) if n else float("nan")


def brier_decomposition(p: np.ndarray, y: np.ndarray, bins: int = 10) -> dict[str, float]:
    """Murphy decomposition over equal-mass bins: Brier ~= reliability - resolution + uncertainty.
    The binned identity is approximate; the within-bin residual is reported explicitly."""
    n = p.size
    ybar = float(y.mean())
    rel = res = 0.0
    for b in equal_mass_bins(p, y, bins):
        w = b["n"] / n
        rel += w * (b["mean_p"] - b["event_rate"]) ** 2
        res += w * (b["event_rate"] - ybar) ** 2
    unc = ybar * (1 - ybar)
    brier = float(np.mean((p - y) ** 2))
    return {"brier": brier, "reliability": rel, "resolution": res, "uncertainty": unc,
            "residual": brier - (rel - res + unc)}


def first_last(dates: np.ndarray) -> tuple[str, str]:
    if dates.size == 0:
        return "", ""
    d = np.sort(dates)
    return str(d[0]), str(d[-1])


def assert_fit_window(dates: np.ndarray, lo: date, hi: date, what: str) -> None:
    """Fit isolation: every fit row's target session lies in [lo, hi]."""
    if dates.size and (min(dates) < lo or max(dates) > hi):
        raise AssertionError(f"{what}: fit rows outside [{lo}, {hi}]: {min(dates)}..{max(dates)}")


def finite(x: float) -> float | None:
    return x if isinstance(x, float) and math.isfinite(x) else None
