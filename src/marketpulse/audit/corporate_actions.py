"""Corporate-action diagnostics for daily bars.

- Split-like overnight jumps: O_t / C_{t-1} close to a common split factor.
- Adjustment inference from the ``adj close / close`` ratio.
- Known-split probes: whether a documented split shows up as a price jump (unadjusted OHLC)
  or not (split-adjusted OHLC).
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import date

import polars as pl

# Forward splits shrink the price (ratio ~ 1/f); reverse splits grow it (ratio ~ f).
SPLIT_FACTORS: tuple[float, ...] = (2, 3, 4, 5, 7, 8, 10, 15, 20, 1.5, 1.25, 4 / 3)
LOG_TOL = 0.04  # |ln(ratio) - ln(candidate)| tolerance (~4%)
MIN_ABS_LOG_JUMP = math.log(1.2)


def nearest_split_factor(ratio: float, tol: float = LOG_TOL) -> float | None:
    """Return the signed candidate factor matched by an overnight price ratio, else None.

    ratio = open_t / close_{t-1}. A 2-for-1 forward split gives ratio ~ 0.5 -> returns 0.5.
    A 1-for-10 reverse split gives ratio ~ 10 -> returns 10.
    """
    if not (ratio > 0) or math.isinf(ratio):
        return None
    lr = math.log(ratio)
    if abs(lr) < MIN_ABS_LOG_JUMP:
        return None
    for f in SPLIT_FACTORS:
        for cand in (f, 1 / f):
            if abs(lr - math.log(cand)) < tol:
                return cand
    return None


def split_like_jump_expr(tol: float = LOG_TOL) -> pl.Expr:
    lr = (pl.col("open") / pl.col("close").shift(1)).log()
    same = pl.col("ticker") == pl.col("ticker").shift(1)
    hits = [((lr - math.log(c)).abs() < tol) for f in SPLIT_FACTORS for c in (f, 1 / f)]
    return (same & (lr.abs() >= MIN_ABS_LOG_JUMP) & pl.any_horizontal(hits)).fill_null(False)


def adj_ratio_step_expr(min_step: float = 1e-4) -> pl.Expr:
    """True where adj_close/close changes between consecutive rows (dividend or split step)."""
    k = pl.col("adj_close") / pl.col("close")
    same = pl.col("ticker") == pl.col("ticker").shift(1)
    return (same & ((k / k.shift(1)).log().abs() > min_step)).fill_null(False)


@dataclass(frozen=True)
class KnownSplit:
    ticker: str
    ex_date: date
    ratio_new_per_old: float  # e.g. 4.0 for 4-for-1
    reference: str


# Widely documented splits used as probes. Source references are public company announcements;
# the probe tests the DATASET's behaviour, not these facts.
KNOWN_SPLITS: tuple[KnownSplit, ...] = (
    KnownSplit("AAPL", date(2014, 6, 9), 7.0, "Apple 7-for-1, ex 2014-06-09"),
    KnownSplit("AAPL", date(2020, 8, 31), 4.0, "Apple 4-for-1, ex 2020-08-31"),
    KnownSplit("TSLA", date(2020, 8, 31), 5.0, "Tesla 5-for-1, ex 2020-08-31"),
    KnownSplit("TSLA", date(2022, 8, 25), 3.0, "Tesla 3-for-1, ex 2022-08-25"),
    KnownSplit("NVDA", date(2021, 7, 20), 4.0, "NVIDIA 4-for-1, ex 2021-07-20"),
    KnownSplit("AMZN", date(2022, 6, 6), 20.0, "Amazon 20-for-1, ex 2022-06-06"),
    KnownSplit("GOOGL", date(2022, 7, 18), 20.0, "Alphabet 20-for-1, ex 2022-07-18"),
)


# FNSPID price files concatenate two download vintages. Observed (2026-12-16 audit) last-date
# clusters of the older vintage; tickers that continue past one of these dates switch adjustment
# basis at the next session (e.g. AAPL 2020-07-06, IBM 2020-04-02). PROPOSED rule (D-033):
# the gap target is not constructable on the first session after any of these dates.
FNSPID_VINTAGE_SEAM_LAST_DATES: tuple[date, ...] = (date(2020, 4, 1), date(2020, 6, 19), date(2020, 7, 2))


def vintage_seam_expr(seam_last_dates: tuple[date, ...] = FNSPID_VINTAGE_SEAM_LAST_DATES) -> pl.Expr:
    """True on a row whose previous row (same ticker) is a seam last-date: the gap spans two vintages."""
    same = (pl.col("ticker") == pl.col("ticker").shift(1)).fill_null(False)
    return same & pl.col("session_date").shift(1).is_in(list(seam_last_dates)).fill_null(False)


def classify_split_behaviour(gap_ratio: float, split_ratio: float, tol: float = 0.1) -> str:
    """Interpret open_ex / close_prev on a known ex-date.

    ~1/split_ratio -> 'unadjusted' ; within normal range of 1 -> 'split_adjusted' ; else 'ambiguous'.
    """
    if not (gap_ratio > 0):
        return "missing"
    lr = math.log(gap_ratio)
    if abs(lr + math.log(split_ratio)) < tol:
        return "unadjusted"
    if abs(lr) < tol:
        return "split_adjusted"
    return "ambiguous"
