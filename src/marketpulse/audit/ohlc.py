"""Daily OHLCV validity checks and target-constructability flags (Polars).

Input frame columns: ticker, session_date (pl.Date), open, high, low, close, volume (Float64),
sorted by (ticker, session_date) ascending. Checks only add boolean columns; no row is
dropped or modified. No forward fill (Phase 1 rule).

Constructability flags state whether a target COULD be computed from the row; they do not
compute or summarise target values (test-window protection, D-015).
"""

from __future__ import annotations

import polars as pl

# Relative tolerance used for "tolerant" ordering checks. Source prices look float32-derived
# (e.g. 11.0600004196167), so exact float comparison can flag representational noise.
REL_TOL = 1e-6

PRICE_COLS = ("open", "high", "low", "close")


def _le(a: pl.Expr, b: pl.Expr, tol: float) -> pl.Expr:
    return a <= b * (1 + tol)


def ohlc_flags(df: pl.DataFrame, rel_tol: float = REL_TOL) -> pl.DataFrame:
    o, h, lo, c, v = (pl.col(x) for x in ("open", "high", "low", "close", "volume"))
    max_oc = pl.max_horizontal(o, c)
    min_oc = pl.min_horizontal(o, c)
    any_null = pl.any_horizontal([pl.col(x).is_null() | pl.col(x).is_nan() for x in (*PRICE_COLS, "volume")])
    nonpos = pl.any_horizontal([pl.col(x) <= 0 for x in PRICE_COLS])
    prev_same = pl.col("ticker") == pl.col("ticker").shift(1)
    stale = prev_same & pl.all_horizontal([pl.col(x) == pl.col(x).shift(1) for x in (*PRICE_COLS, "volume")])
    return df.with_columns(
        f_any_null=any_null.fill_null(True),
        f_nonpositive_price=nonpos.fill_null(False),
        f_negative_volume=(v < 0).fill_null(False),
        f_zero_volume=(v == 0).fill_null(False),
        f_high_lt_max_oc_strict=(h < max_oc).fill_null(False),
        f_low_gt_min_oc_strict=(lo > min_oc).fill_null(False),
        f_high_lt_low_strict=(h < lo).fill_null(False),
        f_high_lt_max_oc_tol=(~_le(max_oc, h, rel_tol)).fill_null(False),
        f_low_gt_min_oc_tol=(~_le(lo, min_oc, rel_tol)).fill_null(False),
        f_high_lt_low_tol=(~_le(lo, h, rel_tol)).fill_null(False),
        f_high_eq_low=(h == lo).fill_null(False),
        f_stale_repeat=stale.fill_null(False),
    )


def row_valid_expr() -> pl.Expr:
    """D-008 (PROPOSED) valid-session rule, evaluated with the tolerant OHLC checks."""
    return ~(
        pl.col("f_any_null")
        | pl.col("f_nonpositive_price")
        | pl.col("f_negative_volume")
        | pl.col("f_zero_volume")
        | pl.col("f_high_lt_max_oc_tol")
        | pl.col("f_low_gt_min_oc_tol")
        | pl.col("f_high_lt_low_tol")
        | pl.col("f_stale_repeat")
        | ~pl.col("f_on_calendar")
        | pl.col("f_duplicate_date")
    )


def add_constructability(df: pl.DataFrame, prev_session_col: str = "xnys_prev_session") -> pl.DataFrame:
    """Flags: range target constructable on this row; gap target constructable on this row.

    Gap requires the immediately preceding row of the same ticker to be the previous XNYS
    session AND valid. ``prev_session_col`` holds the XNYS session preceding session_date.
    """
    same = (pl.col("ticker") == pl.col("ticker").shift(1)).fill_null(False)
    prev_is_prev_session = same & (pl.col("session_date").shift(1) == pl.col(prev_session_col)).fill_null(False)
    return df.with_columns(
        can_range=pl.col("row_valid"),
        can_gap=pl.col("row_valid") & prev_is_prev_session & pl.col("row_valid").shift(1).fill_null(False),
        gap_blocked_by_missing_prev_session=same & ~prev_is_prev_session,
    )
