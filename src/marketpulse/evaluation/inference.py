"""Forecast-comparison inference (D-016): Diebold-Mariano with a Newey-West HAC variance, Holm
step-down adjustment, TOST equivalence at a relative margin (D-017) and the D-046 precision rule.

All functions take a per-date loss differential series `d` ordered by date, where the loss of
each date is first averaged across issues (cross-sectional dependence; research plan §7).
Sign convention is the caller's; the docstrings below use d_t = L_ref(t) - L_model(t) only where
stated. NumPy and the standard library only (no SciPy; D-042 precedent).
"""

from __future__ import annotations

import math
from dataclasses import asdict, dataclass
from typing import Any

import numpy as np


# --------------------------------------------------------------------------- Student-t distribution
def _betacf(a: float, b: float, x: float, max_iter: int = 300, eps: float = 3e-16) -> float:
    """Continued fraction for the regularised incomplete beta function (modified Lentz)."""
    tiny = 1e-300
    qab, qap, qam = a + b, a + 1.0, a - 1.0
    c, d = 1.0, 1.0 - qab * x / qap
    d = 1.0 / (d if abs(d) > tiny else tiny)
    h = d
    for m in range(1, max_iter + 1):
        m2 = 2 * m
        aa = m * (b - m) * x / ((qam + m2) * (a + m2))
        d = 1.0 + aa * d
        d = 1.0 / (d if abs(d) > tiny else tiny)
        c = 1.0 + aa / c
        c = c if abs(c) > tiny else tiny
        h *= d * c
        aa = -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2))
        d = 1.0 + aa * d
        d = 1.0 / (d if abs(d) > tiny else tiny)
        c = 1.0 + aa / c
        c = c if abs(c) > tiny else tiny
        delta = d * c
        h *= delta
        if abs(delta - 1.0) < eps:
            break
    return h


def betainc_reg(a: float, b: float, x: float) -> float:
    """Regularised incomplete beta I_x(a, b) for a, b > 0 and 0 <= x <= 1."""
    if x <= 0.0:
        return 0.0
    if x >= 1.0:
        return 1.0
    ln_front = math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b) + a * math.log(x) + b * math.log1p(-x)
    front = math.exp(ln_front)
    if x < (a + 1.0) / (a + b + 2.0):
        return front * _betacf(a, b, x) / a
    return 1.0 - front * _betacf(b, a, 1.0 - x) / b


def t_cdf(t: float, df: float) -> float:
    """CDF of Student's t with `df` degrees of freedom."""
    if not math.isfinite(t):
        return 0.0 if t < 0 else 1.0
    x = df / (df + t * t)
    tail = 0.5 * betainc_reg(df / 2.0, 0.5, x)     # P(T > |t|)
    return 1.0 - tail if t > 0 else tail


def t_ppf(p: float, df: float) -> float:
    """Quantile of Student's t by bisection on t_cdf (adequate for reporting critical values)."""
    lo, hi = -1e3, 1e3
    for _ in range(200):
        mid = 0.5 * (lo + hi)
        if t_cdf(mid, df) < p:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


# --------------------------------------------------------------------------- HAC variance
def newey_west_lag(n: int) -> int:
    """Pre-declared lag rule (Newey and West 1994 rule of thumb): floor(4 * (n / 100) ** (2 / 9))."""
    return int(math.floor(4.0 * (n / 100.0) ** (2.0 / 9.0))) if n > 0 else 0


def newey_west_lrv(d: np.ndarray, lag: int | None = None) -> tuple[float, int]:
    """Bartlett-kernel long-run variance of a series (non-negative by construction). Returns (lrv, lag)."""
    x = np.asarray(d, dtype=float)
    n = x.size
    L = newey_west_lag(n) if lag is None else int(lag)
    L = max(0, min(L, n - 1))
    e = x - x.mean()
    lrv = float(e @ e) / n
    for k in range(1, L + 1):
        gk = float(e[k:] @ e[:-k]) / n
        lrv += 2.0 * (1.0 - k / (L + 1.0)) * gk
    return max(lrv, 0.0), L


# --------------------------------------------------------------------------- Diebold-Mariano
@dataclass
class DMResult:
    n_dates: int
    mean_diff: float
    se_hac: float
    lag: int
    dm_stat: float          # Harvey-Leybourne-Newbold corrected (h = 1)
    p_two_sided: float      # Student t with n - 1 df
    df: int

    def as_dict(self) -> dict[str, Any]:
        return asdict(self)


def diebold_mariano(d: np.ndarray, lag: int | None = None, h: int = 1) -> DMResult:
    """DM test of E[d_t] = 0 with a Newey-West HAC variance and the HLN small-sample correction."""
    x = np.asarray(d, dtype=float)
    x = x[np.isfinite(x)]
    n = x.size
    if n < 3:
        return DMResult(n, float("nan"), float("nan"), 0, float("nan"), float("nan"), max(n - 1, 0))
    lrv, L = newey_west_lrv(x, lag)
    se = math.sqrt(lrv / n)
    mean = float(x.mean())
    if se == 0.0:
        stat = 0.0 if mean == 0.0 else math.copysign(math.inf, mean)
    else:
        hln = math.sqrt((n + 1 - 2 * h + h * (h - 1) / n) / n)
        stat = mean / se * hln
    p = 2.0 * (1.0 - t_cdf(abs(stat), n - 1)) if math.isfinite(stat) else 0.0
    return DMResult(n, mean, se, L, stat, min(1.0, max(0.0, p)), n - 1)


# --------------------------------------------------------------------------- multiplicity
def holm(pvalues: dict[str, float], alpha: float = 0.05) -> dict[str, dict[str, Any]]:
    """Holm step-down: adjusted p_(i) = max_{j<=i} min(1, (m - j + 1) p_(j)); reject where <= alpha."""
    items = sorted(((k, v) for k, v in pvalues.items()), key=lambda kv: (kv[1] if math.isfinite(kv[1]) else 2.0, kv[0]))
    m = len(items)
    out: dict[str, dict[str, Any]] = {}
    running = 0.0
    for i, (k, p) in enumerate(items):
        adj = min(1.0, (m - i) * p) if math.isfinite(p) else 1.0
        running = max(running, adj)
        out[k] = {"p_raw": p, "p_holm": running, "rank": i + 1, "reject": running <= alpha}
    return out


# --------------------------------------------------------------------------- equivalence
@dataclass
class TOSTResult:
    margin_abs: float
    margin_rel: float
    p_lower: float
    p_upper: float
    p_tost: float
    ci90_lo: float
    ci90_hi: float
    equivalent: bool

    def as_dict(self) -> dict[str, Any]:
        return asdict(self)


def tost(d: np.ndarray, ref_loss: float, delta_rel: float, alpha: float = 0.05, lag: int | None = None) -> TOSTResult:
    """Two one-sided tests of |E[d]| < delta_rel * ref_loss using the DM HAC standard error.

    `ref_loss` (mean loss of the reference on the common rows) is treated as fixed. Equivalent
    iff both one-sided p-values are below alpha, i.e. the (1 - 2 alpha) CI lies inside the margin.
    """
    dm = diebold_mariano(d, lag)
    m = delta_rel * ref_loss
    if not math.isfinite(dm.se_hac) or dm.n_dates < 3:
        return TOSTResult(m, delta_rel, float("nan"), float("nan"), float("nan"), float("nan"), float("nan"), False)
    se, df = dm.se_hac, dm.df
    if se == 0.0:
        inside = -m < dm.mean_diff < m
        p = 0.0 if inside else 1.0
        return TOSTResult(m, delta_rel, p, p, p, dm.mean_diff, dm.mean_diff, inside)
    p_lower = 1.0 - t_cdf((dm.mean_diff + m) / se, df)    # H0: mu <= -m
    p_upper = t_cdf((dm.mean_diff - m) / se, df)          # H0: mu >= +m
    tq = t_ppf(1.0 - alpha, df)
    lo, hi = dm.mean_diff - tq * se, dm.mean_diff + tq * se
    p = max(p_lower, p_upper)
    return TOSTResult(m, delta_rel, p_lower, p_upper, p, lo, hi, bool(p < alpha))


def precision_rule(ci_lo: float, ci_hi: float, ref_loss: float, delta_rel: float) -> dict[str, Any]:
    """D-046: equivalence is attainable only if the validation-estimated 95% CI half-width of the
    relative loss difference does not exceed delta."""
    half = 0.5 * (ci_hi - ci_lo) / ref_loss if ref_loss else float("nan")
    return {"validation_ci95_half_width_rel": half, "delta": delta_rel,
            "equivalence_attainable": bool(math.isfinite(half) and half <= delta_rel)}


def verdict(dm_p_holm: float, mean_diff: float, alpha: float, equivalence: bool | None) -> str:
    """Pre-registered verdict for d = L_ref - L_model (positive = model better):
    improvement | worse | equivalent_within_delta | inconclusive. `equivalence=None` = unattainable (D-046)."""
    if math.isfinite(dm_p_holm) and dm_p_holm <= alpha:
        return "improvement" if mean_diff > 0 else "worse"
    if equivalence:
        return "equivalent_within_delta"
    return "inconclusive"
