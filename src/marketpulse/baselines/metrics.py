"""Point-forecast and probability metrics (NumPy; no scikit-learn dependency, D-042)."""

from __future__ import annotations

import numpy as np


def mae(y: np.ndarray, yhat: np.ndarray) -> float:
    return float(np.mean(np.abs(y - yhat)))


def rmse(y: np.ndarray, yhat: np.ndarray) -> float:
    return float(np.sqrt(np.mean((y - yhat) ** 2)))


def pinball(y: np.ndarray, q: np.ndarray, tau: float) -> float:
    """Mean pinball loss at quantile level tau; pinball(y, q, 0.5) == mae(y, q) / 2."""
    u = y - q
    return float(np.mean(np.maximum(tau * u, (tau - 1.0) * u)))


def brier(y: np.ndarray, p: np.ndarray) -> float:
    return float(np.mean((p - y) ** 2))


def log_loss(y: np.ndarray, p: np.ndarray, clip: float = 1e-15) -> float:
    q = np.clip(p, clip, 1 - clip)
    return float(-np.mean(y * np.log(q) + (1 - y) * np.log(1 - q)))


def roc_auc(y: np.ndarray, p: np.ndarray) -> float | None:
    """Mann-Whitney AUC with average ranks for ties; None when only one class is present."""
    n1 = int(y.sum())
    n0 = y.size - n1
    if n1 == 0 or n0 == 0:
        return None
    order = np.argsort(p, kind="mergesort")
    ranks = np.empty(p.size)
    sp = p[order]
    i = 0
    while i < sp.size:
        j = i
        while j + 1 < sp.size and sp[j + 1] == sp[i]:
            j += 1
        ranks[order[i: j + 1]] = (i + j) / 2.0 + 1.0
        i = j + 1
    return float((ranks[y == 1].sum() - n1 * (n1 + 1) / 2.0) / (n1 * n0))


def average_precision(y: np.ndarray, p: np.ndarray) -> float | None:
    """PR-AUC as average precision: sum over distinct thresholds of (R_k - R_{k-1}) * P_k."""
    n1 = int(y.sum())
    if n1 == 0:
        return None
    order = np.argsort(-p, kind="mergesort")
    ys, ps = y[order], p[order]
    distinct = np.r_[np.flatnonzero(np.diff(ps)), ps.size - 1]   # last index of each tie group
    tp = np.cumsum(ys)[distinct]
    fp = (distinct + 1) - tp
    precision = tp / (tp + fp)
    recall = tp / n1
    return float(np.sum(np.diff(np.r_[0.0, recall]) * precision))


def reliability_table(y: np.ndarray, p: np.ndarray, bins: int = 10) -> list[dict[str, float]]:
    """Equal-mass bins (descriptive diagnostic, not a calibration claim)."""
    order = np.argsort(p, kind="mergesort")
    out = []
    for k, idx in enumerate(np.array_split(order, min(bins, max(1, p.size)))):
        if idx.size:
            out.append({"bin": k, "n": int(idx.size), "mean_p": float(p[idx].mean()), "event_rate": float(y[idx].mean())})
    return out


def select_threshold_max_f1(y_val: np.ndarray, p_val: np.ndarray) -> float | None:
    """Decision threshold chosen on VALIDATION rows only (ties -> lowest threshold)."""
    if y_val.sum() == 0:
        return None
    best_t, best_f1 = None, -1.0
    for t in np.unique(p_val):
        pred = p_val >= t
        tp = float((pred & (y_val == 1)).sum())
        fp = float((pred & (y_val == 0)).sum())
        fn = float((~pred & (y_val == 1)).sum())
        f1 = 2 * tp / (2 * tp + fp + fn) if tp > 0 else 0.0
        if f1 > best_f1:
            best_t, best_f1 = float(t), f1
    return best_t


def thresholded(y: np.ndarray, p: np.ndarray, t: float) -> dict[str, float]:
    pred = p >= t
    tp = float((pred & (y == 1)).sum())
    fp = float((pred & (y == 0)).sum())
    fn = float((~pred & (y == 1)).sum())
    prec = tp / (tp + fp) if tp + fp else float("nan")
    rec = tp / (tp + fn) if tp + fn else float("nan")
    f1 = 2 * tp / (2 * tp + fp + fn) if tp else 0.0
    return {"threshold": t, "precision": prec, "recall": rec, "f1": f1, "accuracy": float((pred == (y == 1)).mean())}
