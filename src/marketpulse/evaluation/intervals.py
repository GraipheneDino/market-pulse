"""Quantile-forecast evaluation (research plan §9) and adaptive conformal inference (H5).

Coverage alone is never "better": width is always reported next to it (PRD §10.5).
Conformal guarantees assume exchangeability. Under temporal dependence ACI gives only long-run
average coverage bounds (research plan §8 caveat), which every report must state.
"""

from __future__ import annotations

from datetime import date
from typing import Any

import numpy as np


def pinball(y: np.ndarray, q: np.ndarray, tau: float) -> float:
    """Mean pinball (quantile) loss: max(tau (y - q), (tau - 1)(y - q)). At tau = 0.5 it equals MAE / 2."""
    u = np.asarray(y, dtype=float) - np.asarray(q, dtype=float)
    return float(np.mean(np.maximum(tau * u, (tau - 1.0) * u)))


def pinball_rows(y: np.ndarray, q: np.ndarray, tau: float) -> np.ndarray:
    u = np.asarray(y, dtype=float) - np.asarray(q, dtype=float)
    return np.maximum(tau * u, (tau - 1.0) * u)


def coverage(y: np.ndarray, q: np.ndarray) -> float:
    """Empirical coverage of an upper quantile: mean(1[y <= q])."""
    return float(np.mean(np.asarray(y) <= np.asarray(q)))


def interval_summary(y: np.ndarray, q50: np.ndarray, q90: np.ndarray) -> dict[str, float]:
    return {"n": int(np.asarray(y).size), "coverage_q90": coverage(y, q90), "pinball_q90": pinball(y, q90, 0.9),
            "pinball_q50": pinball(y, q50, 0.5), "mean_width_q90_minus_q50": float(np.mean(q90 - q50)),
            "median_width_q90_minus_q50": float(np.median(q90 - q50))}


def aci_upper(q: np.ndarray, y: np.ndarray, origin: np.ndarray, target: np.ndarray,
              init_scores: np.ndarray, init_target: np.ndarray, alpha: float = 0.10, gamma: float = 0.005,
              window_sessions: int = 252) -> tuple[np.ndarray, list[dict[str, Any]]]:
    """Adaptive conformal adjustment of an upper quantile forecast (Gibbs and Candes 2021).

    Conformity score s = y - q. For a forecast with origin t the bound is
        q + Quantile_{1 - alpha_t}(S_t),
    where S_t holds the scores whose **target session <= t** (known at the cutoff of t) within the last
    `window_sessions` distinct target sessions: initially calibration-partition scores, then
    evaluation rows as their outcomes become known. After each origin's outcomes are revealed,
    alpha_{t+1} = alpha_t + gamma * (alpha - err_t), err_t = share of that origin's rows with y > bound.
    The quantile level is clipped to [0, 1]; level 1 uses max(S_t) (the infinite-interval case of the
    original method is replaced by the largest observed score).
    """
    q, y = np.asarray(q, dtype=float), np.asarray(y, dtype=float)
    bound = np.empty_like(q)
    scores_all = np.r_[np.asarray(init_scores, dtype=float), y - q]
    tgt_all = np.r_[np.asarray(init_target), target]
    order = np.argsort(tgt_all, kind="mergesort")
    s_sorted, t_sorted = scores_all[order], tgt_all[order]
    uniq_t = np.unique(t_sorted)
    a_t = alpha
    log: list[dict[str, Any]] = []
    for o in np.unique(origin):
        hi = int(np.searchsorted(t_sorted, o, side="right"))           # targets <= o are known
        k = int(np.searchsorted(uniq_t, o, side="right"))
        lo_t = uniq_t[max(0, k - window_sessions)] if k else None
        lo = int(np.searchsorted(t_sorted, lo_t, side="left")) if lo_t is not None else hi
        S = s_sorted[lo:hi]
        m = origin == o
        level = min(max(1.0 - a_t, 0.0), 1.0)
        adj = float(np.quantile(S, level)) if S.size else 0.0
        bound[m] = q[m] + adj
        err = float(np.mean(y[m] > bound[m])) if np.isfinite(y[m]).all() else float("nan")
        log.append({"origin": str(o), "alpha_t": a_t, "adjustment": adj, "n_scores": int(S.size), "err": err})
        if np.isfinite(err):
            a_t = a_t + gamma * (alpha - err)
    return bound, log


def as_date_array(values: list[date] | np.ndarray) -> np.ndarray:
    return np.asarray(values, dtype="datetime64[D]")
