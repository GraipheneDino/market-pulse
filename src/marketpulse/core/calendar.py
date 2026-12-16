"""XNYS session calendar and forecast-cutoff arithmetic.

Sessions come from exchange_calendars (D-011), never from weekday arithmetic.
Cutoff is 20:00 America/New_York on the origin session (PROVISIONAL, D-003).
"""

from __future__ import annotations

from datetime import date, datetime, time
from functools import lru_cache
from zoneinfo import ZoneInfo

import exchange_calendars as xcals
import pandas as pd

NEW_YORK = ZoneInfo("America/New_York")
UTC = ZoneInfo("UTC")
DEFAULT_CUTOFF_LOCAL = time(20, 0, 0)
CALENDAR_START = "1962-01-02"


class CalendarError(ValueError):
    """Raised for dates outside the calendar or invalid session requests."""


@lru_cache(maxsize=1)
def xnys() -> xcals.ExchangeCalendar:
    return xcals.get_calendar("XNYS", start=CALENDAR_START)


@lru_cache(maxsize=1)
def session_dates() -> tuple[date, ...]:
    """All XNYS sessions from CALENDAR_START to the calendar's end, as python dates."""
    return tuple(ts.date() for ts in xnys().sessions)


@lru_cache(maxsize=1)
def _session_set() -> frozenset[date]:
    return frozenset(session_dates())


def is_session(d: date) -> bool:
    return d in _session_set()


def next_session(d: date) -> date:
    """First XNYS session strictly after calendar date d."""
    ts = xnys().date_to_session(pd.Timestamp(d), direction="next")
    if ts.date() == d:
        ts = xnys().next_session(ts)
    return ts.date()


def previous_session(d: date) -> date:
    """Last XNYS session strictly before calendar date d."""
    ts = xnys().date_to_session(pd.Timestamp(d), direction="previous")
    if ts.date() == d:
        ts = xnys().previous_session(ts)
    return ts.date()


def is_early_close(d: date) -> bool:
    if not is_session(d):
        raise CalendarError(f"{d} is not an XNYS session")
    return pd.Timestamp(d) in xnys().early_closes


def cutoff_utc(origin_session: date, local_cutoff: time = DEFAULT_CUTOFF_LOCAL) -> datetime:
    """Forecast cutoff for an origin session, as an aware UTC datetime.

    Under EDT the 20:00 cutoff is 00:00Z on the NEXT UTC calendar date; under EST it is 01:00Z.
    """
    if not is_session(origin_session):
        raise CalendarError(f"{origin_session} is not an XNYS session")
    return datetime.combine(origin_session, local_cutoff, tzinfo=NEW_YORK).astimezone(UTC)


def session_open_close_utc(d: date) -> tuple[datetime, datetime]:
    """Scheduled regular-session open and close (UTC) for an XNYS session (early closes honoured)."""
    if not is_session(d):
        raise CalendarError(f"{d} is not an XNYS session")
    ts = pd.Timestamp(d)
    return (xnys().session_open(ts).to_pydatetime().astimezone(UTC),
            xnys().session_close(ts).to_pydatetime().astimezone(UTC))


def session_table(start: date, end: date, local_cutoff: time = DEFAULT_CUTOFF_LOCAL) -> "pl.DataFrame":
    """One row per XNYS session in [start, end] plus one session either side for neighbour lookups.

    Columns: session_date, session_idx (global ordinal), prev_session, next_session, open_utc,
    close_utc, is_early_close, cutoff_utc.
    """
    import polars as pl

    cal = xnys()
    sessions = cal.sessions
    lo = max(0, int(sessions.searchsorted(pd.Timestamp(start))) - 1)
    hi = min(len(sessions) - 1, int(sessions.searchsorted(pd.Timestamp(end), side="right")))
    sel = sessions[lo: hi + 1]
    early = set(cal.early_closes)
    rows = []
    for i, ts in enumerate(sel):
        d = ts.date()
        o, c = cal.session_open(ts), cal.session_close(ts)
        rows.append({
            "session_date": d,
            "session_idx": lo + i,
            "prev_session": sel[i - 1].date() if i > 0 else (sessions[lo - 1].date() if lo > 0 else None),
            "next_session": sel[i + 1].date() if i + 1 < len(sel) else None,
            "open_utc": o.to_pydatetime().astimezone(UTC),
            "close_utc": c.to_pydatetime().astimezone(UTC),
            "is_early_close": ts in early,
            "cutoff_utc": datetime.combine(d, local_cutoff, tzinfo=NEW_YORK).astimezone(UTC),
        })
    return pl.DataFrame(rows).with_columns(
        pl.col("open_utc", "close_utc", "cutoff_utc").dt.convert_time_zone("UTC"))


def is_us_eastern_dst(d: date) -> bool:
    """True when New York observes daylight time at local noon on d."""
    return bool(datetime.combine(d, time(12), tzinfo=NEW_YORK).dst())
