from datetime import date

import polars as pl

from marketpulse.audit.ohlc import add_constructability, ohlc_flags, row_valid_expr
from marketpulse.core.calendar import previous_session


def _frame(rows: list[tuple]) -> pl.DataFrame:
    df = pl.DataFrame(rows, schema=["ticker", "session_date", "open", "high", "low", "close", "volume"],
                      orient="row")
    return df.with_columns(pl.col(c).cast(pl.Float64) for c in ("open", "high", "low", "close", "volume"))


def test_each_violation_is_flagged() -> None:
    df = _frame([
        ("A", date(2023, 1, 3), 10, 11, 9, 10.5, 100),     # ok
        ("A", date(2023, 1, 4), 10, 9.5, 9, 9.2, 100),     # high < open
        ("A", date(2023, 1, 5), 10, 11, 10.2, 10.5, 100),  # low > open
        ("A", date(2023, 1, 6), 10, 8, 9, 8.5, 100),       # high < low
        ("A", date(2023, 1, 9), 0, 11, 9, 10, 100),        # non-positive
        ("A", date(2023, 1, 10), 10, 11, 9, 10, -5),       # negative volume
        ("A", date(2023, 1, 11), 10, 11, 9, 10, 0),        # zero volume
        ("A", date(2023, 1, 12), None, 11, 9, 10, 1),      # null
    ])
    f = ohlc_flags(df)
    assert f["f_high_lt_max_oc_tol"].to_list() == [False, True, False, True, False, False, False, False]
    assert f["f_low_gt_min_oc_tol"].to_list()[2] is True
    assert f["f_high_lt_low_tol"].to_list()[3] is True
    assert f["f_nonpositive_price"].to_list()[4] is True
    assert f["f_negative_volume"].to_list()[5] is True
    assert f["f_zero_volume"].to_list()[6] is True
    assert f["f_any_null"].to_list()[7] is True


def test_float32_noise_is_tolerated_but_counted_strictly() -> None:
    df = _frame([("A", date(2023, 1, 3), 11.0600004196167, 11.06, 10.9, 11.0, 1)])
    f = ohlc_flags(df)
    assert f["f_high_lt_max_oc_strict"][0] is True
    assert f["f_high_lt_max_oc_tol"][0] is False


def test_stale_repeat_flag() -> None:
    df = _frame([("A", date(2023, 1, 3), 10, 11, 9, 10, 5), ("A", date(2023, 1, 4), 10, 11, 9, 10, 5),
                 ("B", date(2023, 1, 4), 10, 11, 9, 10, 5)])
    assert ohlc_flags(df)["f_stale_repeat"].to_list() == [False, True, False]


def test_gap_constructability_requires_consecutive_valid_session() -> None:
    df = _frame([
        ("A", date(2023, 1, 3), 10, 11, 9, 10, 5),
        ("A", date(2023, 1, 4), 10, 11, 9, 10.1, 5),
        ("A", date(2023, 1, 6), 10, 11, 9, 10.2, 5),   # 2023-01-05 missing -> no gap
        ("B", date(2023, 1, 9), 10, 11, 9, 10.3, 5),   # first row of a ticker -> no gap
    ])
    df = ohlc_flags(df).with_columns(f_on_calendar=pl.lit(True), f_duplicate_date=pl.lit(False))
    df = df.with_columns(row_valid=row_valid_expr(),
                         xnys_prev_session=pl.col("session_date").map_elements(previous_session,
                                                                               return_dtype=pl.Date))
    out = add_constructability(df)
    assert out["can_range"].to_list() == [True, True, True, True]
    assert out["can_gap"].to_list() == [False, True, False, False]
    assert out["gap_blocked_by_missing_prev_session"].to_list() == [False, False, True, False]
    assert out.height == df.height  # nothing dropped, nothing filled
