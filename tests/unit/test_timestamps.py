from datetime import date, datetime, timezone

import polars as pl
import pytest

from marketpulse.audit.timestamps import TsClass, classify_expr, classify_fnspid_date, instant_expr

CASES = [
    ("2020-06-05 06:30:54 UTC", TsClass.CLOCK_TIME),
    ("2020-05-22 00:00:00 UTC", TsClass.MIDNIGHT_PLACEHOLDER),
    ("2023-12-16 23:00:00 UTC", TsClass.ROUND_HOUR),
    ("2023-12-16 23:00:01 UTC", TsClass.CLOCK_TIME),
    ("2023-12-16 00:30:00 UTC", TsClass.CLOCK_TIME),
    ("2023-02-30 10:00:00 UTC", TsClass.MALFORMED),     # impossible date
    ("2023-12-16T10:00:00Z", TsClass.MALFORMED),        # different format
    ("2023-12-16", TsClass.MALFORMED),
    ("", TsClass.MISSING),
    ("   ", TsClass.MISSING),
    (None, TsClass.MISSING),
]


@pytest.mark.parametrize("raw,expected", CASES)
def test_classify(raw: str | None, expected: TsClass) -> None:
    assert classify_fnspid_date(raw).ts_class is expected


def test_midnight_is_date_only_never_an_instant() -> None:
    p = classify_fnspid_date("2020-05-22 00:00:00 UTC")
    assert p.instant_utc is None
    assert p.source_date == date(2020, 5, 22)


def test_clock_time_instant_is_utc() -> None:
    p = classify_fnspid_date("2020-06-05 06:30:54 UTC")
    assert p.instant_utc == datetime(2020, 6, 5, 6, 30, 54, tzinfo=timezone.utc)


def test_vectorised_parity_with_pure_function() -> None:
    raws = [c[0] for c in CASES]
    df = pl.DataFrame({"raw_date": raws}, schema={"raw_date": pl.Utf8})
    out = df.with_columns(cls=classify_expr(), inst=instant_expr())
    for raw, cls, inst in zip(raws, out["cls"], out["inst"]):
        ref = classify_fnspid_date(raw)
        assert cls == ref.ts_class.value, raw
        if ref.ts_class in (TsClass.CLOCK_TIME, TsClass.ROUND_HOUR):
            assert inst == ref.instant_utc, raw
        else:
            assert inst is None, raw


def test_raw_column_is_not_modified() -> None:
    df = pl.DataFrame({"raw_date": ["2020-05-22 00:00:00 UTC"]})
    out = df.with_columns(cls=classify_expr())
    assert out["raw_date"].to_list() == ["2020-05-22 00:00:00 UTC"]
