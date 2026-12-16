from datetime import date

import polars as pl
import pytest

from marketpulse.audit.corporate_actions import (
    adj_ratio_step_expr,
    classify_split_behaviour,
    nearest_split_factor,
    split_like_jump_expr,
)


@pytest.mark.parametrize("ratio,expected", [
    (0.5, 0.5), (0.251, 0.25), (1 / 7, 1 / 7), (10.2, 10), (1.01, None), (0.97, None), (0.0, None),
])
def test_nearest_split_factor(ratio: float, expected: float | None) -> None:
    got = nearest_split_factor(ratio)
    assert (got is None and expected is None) or got == pytest.approx(expected)


def test_known_split_interpretation() -> None:
    assert classify_split_behaviour(0.25, 4.0) == "unadjusted"
    assert classify_split_behaviour(1.003, 4.0) == "split_adjusted"
    assert classify_split_behaviour(0.6, 4.0) == "ambiguous"
    assert classify_split_behaviour(float("nan"), 4.0) == "missing"


def test_split_like_jump_expr_only_within_ticker() -> None:
    df = pl.DataFrame({
        "ticker": ["A", "A", "B"],
        "session_date": [date(2020, 8, 28), date(2020, 8, 31), date(2020, 8, 31)],
        "open": [500.0, 127.0, 250.0],
        "close": [499.0, 129.0, 251.0],
    })
    assert df.select(split_like_jump_expr())[:, 0].to_list() == [False, True, False]


def test_vintage_seam_marks_first_session_after_seam_only() -> None:
    from marketpulse.audit.corporate_actions import vintage_seam_expr

    df = pl.DataFrame({
        "ticker": ["AAPL", "AAPL", "AAPL", "IBM", "IBM", "XYZ"],
        "session_date": [date(2020, 7, 1), date(2020, 7, 2), date(2020, 7, 6),
                         date(2020, 4, 1), date(2020, 4, 2), date(2020, 7, 6)],
    })
    assert df.select(vintage_seam_expr())[:, 0].to_list() == [False, False, True, False, True, False]


def test_adj_ratio_step_marks_dividend_change() -> None:
    df = pl.DataFrame({"ticker": ["K"] * 3, "close": [50.0, 50.0, 50.0], "adj_close": [49.0, 49.0, 50.0]})
    assert df.select(adj_ratio_step_expr())[:, 0].to_list() == [False, False, True]
