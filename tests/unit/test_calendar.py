from datetime import date, datetime, timezone

import pytest

from marketpulse.core.calendar import (
    CalendarError,
    cutoff_utc,
    is_early_close,
    is_session,
    next_session,
    previous_session,
)

CLOSED = [
    date(2001, 9, 11), date(2001, 9, 12), date(2001, 9, 13), date(2001, 9, 14),  # 9/11
    date(2004, 6, 11),   # Reagan day of mourning
    date(2007, 1, 2),    # Ford day of mourning
    date(2012, 10, 29), date(2012, 10, 30),  # Hurricane Sandy
    date(2018, 12, 5),   # G.H.W. Bush day of mourning
    date(2025, 1, 9),    # Carter day of mourning
    date(2023, 12, 25),  # Christmas
    date(2023, 12, 16),  # Saturday
]


@pytest.mark.parametrize("d", CLOSED)
def test_closed_days(d: date) -> None:
    assert not is_session(d)


def test_open_days() -> None:
    assert is_session(date(2001, 9, 17))
    assert is_session(date(2012, 10, 31))


def test_early_closes() -> None:
    assert is_early_close(date(2023, 11, 24))   # day after Thanksgiving
    assert is_early_close(date(2023, 7, 3))
    assert not is_early_close(date(2023, 11, 27))


def test_next_and_previous_session_skip_closures() -> None:
    assert next_session(date(2001, 9, 10)) == date(2001, 9, 17)
    assert previous_session(date(2001, 9, 17)) == date(2001, 9, 10)
    assert next_session(date(2023, 12, 22)) == date(2023, 12, 26)


def test_cutoff_edt_is_next_utc_day_midnight() -> None:
    assert cutoff_utc(date(2023, 6, 15)) == datetime(2023, 6, 16, 0, 0, tzinfo=timezone.utc)


def test_cutoff_est_is_0100z() -> None:
    assert cutoff_utc(date(2023, 12, 15)) == datetime(2023, 12, 16, 1, 0, tzinfo=timezone.utc)


def test_cutoff_across_dst_transitions_2023() -> None:
    assert cutoff_utc(date(2023, 3, 10)) == datetime(2023, 3, 11, 1, 0, tzinfo=timezone.utc)   # EST
    assert cutoff_utc(date(2023, 3, 13)) == datetime(2023, 3, 14, 0, 0, tzinfo=timezone.utc)   # EDT
    assert cutoff_utc(date(2023, 11, 3)) == datetime(2023, 11, 4, 0, 0, tzinfo=timezone.utc)   # EDT
    assert cutoff_utc(date(2023, 11, 6)) == datetime(2023, 11, 7, 1, 0, tzinfo=timezone.utc)   # EST


def test_cutoff_rejects_non_session() -> None:
    with pytest.raises(CalendarError):
        cutoff_utc(date(2023, 12, 25))
