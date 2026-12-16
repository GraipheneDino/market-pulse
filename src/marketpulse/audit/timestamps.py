"""FNSPID `Date` string parsing and timestamp-quality classification.

The raw string is never modified. Parsing yields a *new* value plus a class:

- ``clock_time``           second-level clock time that is not a round hour
- ``round_hour``           HH:00:00 with HH != 00 (coarse; may be a converted date)
- ``midnight_placeholder`` 00:00:00 -> treated as DATE-ONLY; no instant is produced
- ``malformed``            unparseable or impossible calendar value
- ``missing``              null / empty

A date-only value is never converted into an exact time (Phase 1 rule).
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date, datetime, timezone
from enum import StrEnum

import polars as pl

FNSPID_DATE_RE = r"^(\d{4})-(\d{2})-(\d{2}) (\d{2}):(\d{2}):(\d{2}) UTC$"
_PATTERN = re.compile(FNSPID_DATE_RE)


class TsClass(StrEnum):
    CLOCK_TIME = "clock_time"
    ROUND_HOUR = "round_hour"
    MIDNIGHT_PLACEHOLDER = "midnight_placeholder"
    MALFORMED = "malformed"
    MISSING = "missing"


@dataclass(frozen=True)
class ParsedTimestamp:
    ts_class: TsClass
    source_date: date | None       # calendar date as written in the source (UTC label)
    instant_utc: datetime | None   # only for clock_time / round_hour
    reason: str


def classify_fnspid_date(raw: str | None) -> ParsedTimestamp:
    if raw is None or raw.strip() == "":
        return ParsedTimestamp(TsClass.MISSING, None, None, "null_or_empty")
    m = _PATTERN.match(raw)
    if m is None:
        return ParsedTimestamp(TsClass.MALFORMED, None, None, "pattern_mismatch")
    y, mo, d, hh, mi, ss = (int(g) for g in m.groups())
    try:
        instant = datetime(y, mo, d, hh, mi, ss, tzinfo=timezone.utc)
    except ValueError:
        return ParsedTimestamp(TsClass.MALFORMED, None, None, "invalid_calendar_value")
    if (hh, mi, ss) == (0, 0, 0):
        return ParsedTimestamp(TsClass.MIDNIGHT_PLACEHOLDER, instant.date(), None, "midnight_date_only")
    if (mi, ss) == (0, 0):
        return ParsedTimestamp(TsClass.ROUND_HOUR, instant.date(), instant, "round_hour")
    return ParsedTimestamp(TsClass.CLOCK_TIME, instant.date(), instant, "clock_time")


def classify_expr(col: str = "raw_date") -> pl.Expr:
    """Vectorised equivalent of :func:`classify_fnspid_date` (parity-tested)."""
    raw = pl.col(col)
    parts = raw.str.extract_groups(FNSPID_DATE_RE)
    hh, mi, ss = (parts.struct.field(str(i)).cast(pl.Int32) for i in (4, 5, 6))
    instant = raw.str.strptime(pl.Datetime("us", "UTC"), "%Y-%m-%d %H:%M:%S UTC", strict=False)
    return (
        pl.when(raw.is_null() | (raw.str.strip_chars() == ""))
        .then(pl.lit(TsClass.MISSING.value))
        .when(~raw.str.contains(FNSPID_DATE_RE) | instant.is_null())
        .then(pl.lit(TsClass.MALFORMED.value))
        .when((hh == 0) & (mi == 0) & (ss == 0))
        .then(pl.lit(TsClass.MIDNIGHT_PLACEHOLDER.value))
        .when((mi == 0) & (ss == 0))
        .then(pl.lit(TsClass.ROUND_HOUR.value))
        .otherwise(pl.lit(TsClass.CLOCK_TIME.value))
    )


def instant_expr(col: str = "raw_date") -> pl.Expr:
    """Parsed UTC instant; null for date-only placeholders and invalid rows."""
    raw = pl.col(col)
    instant = raw.str.strptime(pl.Datetime("us", "UTC"), "%Y-%m-%d %H:%M:%S UTC", strict=False)
    return pl.when(instant.dt.time() == pl.time(0, 0, 0)).then(None).otherwise(instant)


def source_date_expr(col: str = "raw_date") -> pl.Expr:
    """Calendar date as written (the source's UTC-labelled date). Not a session date."""
    return pl.col(col).str.strptime(pl.Datetime("us", "UTC"), "%Y-%m-%d %H:%M:%S UTC", strict=False).dt.date()
