"""Bar preparation and next-session target labels.

Bar level (one row per security-session, after conflict handling):
  range_log_s = ln(H_s / L_s)                       if the bar is valid
  gap_signed_log_s = ln(O_s / C_prev)               if bar and the IMMEDIATELY preceding XNYS
  gap_abs_log_s = |gap_signed_log_s|                session's bar are valid, both verified, and
                                                    no adjustment-basis break between them
Sample level: labels are the bar-level values at the TARGET session.

Duplicates: identical duplicate bars are collapsed (documented precedence: identical content);
conflicting duplicates are quarantined (reason ``conflicting_duplicate``) — never silently chosen.
"""

from __future__ import annotations

import polars as pl

from marketpulse.audit.ohlc import ohlc_flags

BAR_REASONS = ("off_calendar", "conflicting_duplicate", "null_field", "nonpositive_price",
               "ohlc_inconsistent", "zero_volume", "stale_repeat", "adjustment_unverified")
VALUE_COLS = ["open_split", "high_split", "low_split", "close_split", "volume"]


def resolve_duplicates(bars: pl.DataFrame) -> tuple[pl.DataFrame, pl.DataFrame]:
    """Return (unique bars incl. a conflict flag, report of duplicate keys)."""
    key = ["security_id", "session_date"]
    g = bars.group_by(key).agg(n_rows=pl.len(), n_distinct=pl.struct(VALUE_COLS).n_unique())
    report = g.filter(pl.col("n_rows") > 1).with_columns(
        resolution=pl.when(pl.col("n_distinct") == 1).then(pl.lit("collapsed_identical"))
        .otherwise(pl.lit("quarantined_conflict"))).sort(key)
    uniq = bars.unique(subset=key + VALUE_COLS, keep="first", maintain_order=True)
    uniq = uniq.join(g.select(*key, conflict=pl.col("n_distinct") > 1), on=key, how="left")
    # conflicting keys keep ONE row only as a placeholder carrying the conflict flag (values nulled)
    uniq = uniq.unique(subset=key, keep="first", maintain_order=True).with_columns(
        [pl.when(pl.col("conflict")).then(None).otherwise(pl.col(c)).alias(c) for c in VALUE_COLS])
    return uniq.sort(key), report


def prepare_bars(bars: pl.DataFrame, sessions: pl.DataFrame, rel_tol: float = 1e-6) -> tuple[pl.DataFrame, pl.DataFrame]:
    """Validate bars and compute bar-level range/gap series with reason codes."""
    uniq, dup_report = resolve_duplicates(bars)
    df = uniq.rename({"ticker": "ticker_src"}).with_columns(
        ticker=pl.col("security_id"),  # ohlc_flags groups consecutive rows by this column
        open=pl.col("open_split"), high=pl.col("high_split"), low=pl.col("low_split"),
        close=pl.col("close_split"),
    )
    df = df.join(sessions.select("session_date", "session_idx", "prev_session"), on="session_date", how="left")
    df = ohlc_flags(df.sort("security_id", "session_date"), rel_tol)
    df = df.with_columns(
        bar_reason=pl.when(pl.col("session_idx").is_null()).then(pl.lit("off_calendar"))
        .when(pl.col("conflict")).then(pl.lit("conflicting_duplicate"))
        .when(pl.col("f_any_null")).then(pl.lit("null_field"))
        .when(pl.col("f_nonpositive_price")).then(pl.lit("nonpositive_price"))
        .when(pl.col("f_high_lt_max_oc_tol") | pl.col("f_low_gt_min_oc_tol") | pl.col("f_high_lt_low_tol"))
        .then(pl.lit("ohlc_inconsistent"))
        .when(pl.col("f_zero_volume") | pl.col("f_negative_volume")).then(pl.lit("zero_volume"))
        .when(pl.col("f_stale_repeat")).then(pl.lit("stale_repeat"))
        .when(~pl.col("adjustment_verified")).then(pl.lit("adjustment_unverified"))
        .otherwise(None)
    ).with_columns(bar_valid=pl.col("bar_reason").is_null())
    same = (pl.col("security_id") == pl.col("security_id").shift(1)).fill_null(False)
    prev_ok = same & (pl.col("session_date").shift(1) == pl.col("prev_session")).fill_null(False)
    df = df.with_columns(
        range_log=pl.when(pl.col("bar_valid")).then((pl.col("high") / pl.col("low")).log()),
        gap_reason=pl.when(~pl.col("bar_valid")).then(pl.col("bar_reason"))
        .when(~prev_ok).then(pl.lit("gap_prev_session_missing"))
        .when(~pl.col("bar_valid").shift(1).fill_null(False)).then(pl.lit("gap_prev_bar_invalid"))
        .when(pl.col("basis_break_before")).then(pl.lit("gap_basis_break"))
        .otherwise(None),
        prev_close=pl.when(same).then(pl.col("close").shift(1)),
    ).with_columns(
        gap_signed_log=pl.when(pl.col("gap_reason").is_null()).then((pl.col("open") / pl.col("prev_close")).log()),
    ).with_columns(gap_abs_log=pl.col("gap_signed_log").abs())
    keep = ["security_id", "session_date", "session_idx", "ticker_src", "open", "high", "low", "close", "volume",
            "adjustment_verified", "basis_break_before", "split_event", "dividend_ex", "source_timestamp",
            "source_snapshot_id", "conflict", "bar_reason", "bar_valid", "range_log", "gap_reason",
            "gap_signed_log", "gap_abs_log", "f_high_eq_low"]
    return df.select(keep), dup_report


def attach_labels(samples: pl.DataFrame, bars_prepared: pl.DataFrame) -> pl.DataFrame:
    """Join target-session bar series onto samples; never forward-fill a missing target bar."""
    t = bars_prepared.select(
        "security_id", pl.col("session_date").alias("target_session"),
        "range_log", "gap_signed_log", "gap_abs_log", "bar_reason", "gap_reason",
        pl.col("split_event").alias("target_split_event"), pl.col("dividend_ex").alias("target_dividend_ex"),
        pl.lit(True).alias("_target_bar_present"))
    out = samples.join(t, on=["security_id", "target_session"], how="left")
    return out.with_columns(
        y_range_log=pl.col("range_log"),
        y_range_pct=100 * (pl.col("range_log").exp() - 1),
        y_gap_signed_log=pl.col("gap_signed_log"),
        y_gap_abs_log=pl.col("gap_abs_log"),
        y_gap_pct=100 * (pl.col("gap_abs_log").exp() - 1),
        range_label_reason=pl.when(pl.col("_target_bar_present").is_null()).then(pl.lit("target_bar_missing"))
        .otherwise(pl.col("bar_reason")),
        gap_label_reason=pl.when(pl.col("_target_bar_present").is_null()).then(pl.lit("target_bar_missing"))
        .otherwise(pl.col("gap_reason")),
    ).drop("range_log", "gap_signed_log", "gap_abs_log", "bar_reason", "gap_reason", "_target_bar_present")
