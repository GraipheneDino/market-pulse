"""Distribution-shift diagnostics (research plan §10). Descriptive only; nothing here selects a model."""

from __future__ import annotations

from typing import Any

import numpy as np

PSI_EPS = 1e-4


def psi(ref: np.ndarray, cur: np.ndarray, bins: int = 10) -> float:
    """Population stability index with bin edges at the reference deciles (ties collapsed).
    Empty-bin shares are floored at 1e-4."""
    r = np.asarray(ref, dtype=float)
    c = np.asarray(cur, dtype=float)
    r, c = r[np.isfinite(r)], c[np.isfinite(c)]
    if r.size == 0 or c.size == 0:
        return float("nan")
    edges = np.unique(np.quantile(r, np.linspace(0, 1, bins + 1)))
    if edges.size < 2:
        return 0.0
    edges[0], edges[-1] = -np.inf, np.inf
    pr = np.histogram(r, edges)[0] / r.size
    pc = np.histogram(c, edges)[0] / c.size
    pr, pc = np.maximum(pr, PSI_EPS), np.maximum(pc, PSI_EPS)
    return float(np.sum((pc - pr) * np.log(pc / pr)))


def wasserstein_1d(a: np.ndarray, b: np.ndarray, grid: int = 1001) -> float:
    """W1 distance approximated on a quantile grid: mean_u |F_a^-1(u) - F_b^-1(u)|."""
    x, y = np.asarray(a, dtype=float), np.asarray(b, dtype=float)
    x, y = x[np.isfinite(x)], y[np.isfinite(y)]
    if x.size == 0 or y.size == 0:
        return float("nan")
    u = np.linspace(0.0, 1.0, grid)
    return float(np.mean(np.abs(np.quantile(x, u) - np.quantile(y, u))))


def cusum(z: np.ndarray, k: float = 0.5, h: float = 5.0) -> dict[str, Any]:
    """Two-sided tabular CUSUM on a standardised series (pre-declared k = 0.5, h = 5); descriptive."""
    s_hi = s_lo = 0.0
    hi_path, lo_path, alarms = [], [], []
    for i, v in enumerate(np.asarray(z, dtype=float)):
        if not np.isfinite(v):
            hi_path.append(s_hi)
            lo_path.append(s_lo)
            continue
        s_hi = max(0.0, s_hi + v - k)
        s_lo = max(0.0, s_lo - v - k)
        hi_path.append(s_hi)
        lo_path.append(s_lo)
        if s_hi > h or s_lo > h:
            alarms.append({"index": i, "side": "up" if s_hi > h else "down"})
            s_hi = s_lo = 0.0
    return {"k": k, "h": h, "alarms": alarms, "max_up": float(max(hi_path, default=0.0)),
            "max_down": float(max(lo_path, default=0.0))}


def standardise(d: np.ndarray, mean: float, sd: float) -> np.ndarray:
    return (np.asarray(d, dtype=float) - mean) / sd if sd > 0 else np.zeros_like(np.asarray(d, dtype=float))
