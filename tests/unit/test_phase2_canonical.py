"""Phase 2 canonicalisation rules on synthetic frames."""

from __future__ import annotations

from datetime import date, datetime, timezone

import polars as pl

from marketpulse.core.calendar import session_dates
from marketpulse.datasets.contracts import BARS_SCHEMA, NEWS_SCHEMA, validate
import pytest

from marketpulse.phase2.canonical import (assign_segments, canonical_bars, canonical_news, coverage_intervals,
                                          parse_prices, ranking_table, sec_deny_list, security_master,
                                          universe_membership)

S = [d for d in session_dates() if date(2019, 1, 2) <= d <= date(2021, 12, 31)]


def _bars(ticker: str, days: list[date], price: float = 100.0, vol: float = 1e6) -> pl.DataFrame:
    n = len(days)
    return pl.DataFrame({"ticker": ticker, "session_date": days, "open": [price] * n, "high": [price * 1.01] * n,
                         "low": [price * 0.99] * n, "close": [price] * n, "volume": [vol] * n, "adj_close": [price] * n,
                         **{f"raw_{c}": ["x"] * n for c in ("date", "open", "high", "low", "close", "volume", "adj_close")},
                         "source_file": f"full_history/{ticker}.csv"})


def test_segments_split_on_long_gap_only() -> None:
    days = S[:50] + S[200:260]                       # > 90 calendar days apart
    seg = assign_segments(_bars("NET", days), 90)
    assert seg["security_id"].unique().sort().to_list() == ["NET#0", "NET#1"]
    short = assign_segments(_bars("ABC", S[:50] + S[60:100]), 90)   # short holiday-like hole
    assert short["security_id"].unique().to_list() == ["ABC#0"]
    m = security_master(seg)
    assert m.filter(pl.col("security_id") == "NET#1")["valid_from"][0] == S[200]


def test_seam_jump_dividend_and_contract() -> None:
    days = [d for d in S if date(2020, 6, 1) <= d <= date(2020, 8, 31)]
    b = _bars("AAA", days)
    i_seam = days.index(date(2020, 7, 6))
    i_split = days.index(date(2020, 8, 3))
    i_div = days.index(date(2020, 8, 14))
    opens = b["open"].to_list()
    closes = b["close"].to_list()
    opens[i_seam], closes[i_seam] = 25.0, 25.0          # seam: older vintage unadjusted (ratio 0.25)
    for k in range(i_seam + 1, len(days)):
        opens[k] = closes[k] = 25.0
    opens[i_split] = 12.6                                 # unexplained ~1/2 jump
    adj = [c * (0.99 if k < i_div else 1.0) for k, c in enumerate(closes)]
    b = b.with_columns(open=pl.Series(opens), close=pl.Series(closes), adj_close=pl.Series(adj),
                       high=pl.Series([max(o, c) * 1.01 for o, c in zip(opens, closes)]),
                       low=pl.Series([min(o, c) * 0.99 for o, c in zip(opens, closes)]))
    out = canonical_bars(assign_segments(b, 90), [date(2020, 7, 2)], "snap")
    r = out.to_dicts()
    assert r[i_seam]["basis_break_before"] is True and r[i_seam]["adjustment_verified"] is True
    assert r[i_split]["adjustment_verified"] is False and r[i_split]["unexplained_split_like_jump"] is True
    assert r[i_div]["dividend_ex"] is True and sum(x["dividend_ex"] for x in r) == 1
    assert r[0]["ticker"] == "AAA" and r[0]["security_id"] == "AAA#0"
    validate(out, BARS_SCHEMA, "bars")                    # satisfies the Phase 3 contract


def test_universe_uses_only_pre_year_data_and_ranks_by_dollar_volume() -> None:
    full = [d for d in session_dates() if date(2018, 1, 2) <= d <= date(2021, 12, 31)]
    frames = [assign_segments(_bars(t, full, 10.0, v), 90) for t, v in (("BIG", 9e6), ("MID", 5e6), ("SML", 1e6))]
    young = assign_segments(_bars("NEW", [d for d in full if d >= date(2019, 9, 1)], 10.0, 9e7), 90)
    daily = pl.concat(frames + [young]).lazy()
    rk = ranking_table(daily, (2020, 2021), 252, 252, 1e11, 10)
    u, _ = universe_membership(rk, 2, None)
    y20 = u.filter(pl.col("year") == 2020)
    assert y20["security_id"].to_list() == ["BIG#0", "MID#0"]           # NEW has < 252 sessions before 2020
    assert y20["start_date"][0] == date(2020, 1, 2) and y20["end_date"][0] == date(2020, 12, 31)
    assert u.filter(pl.col("year") == 2021)["security_id"].to_list()[0] == "NEW#0"
    # mutating 2020+ data cannot change 2020 membership
    poisoned = daily.with_columns(volume=pl.when((pl.col("session_date") >= date(2020, 1, 2))
                                                 & (pl.col("ticker") == "SML")).then(1e12).otherwise(pl.col("volume")))
    u2, _ = universe_membership(ranking_table(poisoned, (2020, 2020), 252, 252, 1e11, 10), 2, None)
    assert u2["security_id"].to_list() == y20["security_id"].to_list()


def test_universe_quality_and_equity_exclusions() -> None:
    full = [d for d in session_dates() if date(2018, 1, 2) <= d <= date(2020, 12, 31)]
    stale = [d for d in full if d <= date(2019, 6, 28)]                 # stopped trading mid-2019
    frames = [assign_segments(_bars("AAA", full, 10.0, 5e6), 90), assign_segments(_bars("BBB", full, 10.0, 4e6), 90),
              assign_segments(_bars("ETF", full, 10.0, 9e6), 90), assign_segments(_bars("OLD", stale, 10.0, 8e6), 90),
              assign_segments(_bars("IDX", full, 650.0, 5e8), 90)]      # $325B/day: implausible
    rk = ranking_table(pl.concat(frames).lazy(), (2020, 2020), 252, 252, 1e11, 10)
    reasons = {r["ticker"]: r["quality_reason"] for r in rk.to_dicts()}
    assert reasons["OLD"] == "stale" and reasons["IDX"] == "implausible_dollar_volume" and reasons["AAA"] is None
    members, excl = universe_membership(rk, 2, {"AAA", "BBB", "OLD", "IDX"})
    assert members["ticker"].to_list() == ["AAA", "BBB"]
    assert {(r["ticker"], r["reason"]) for r in excl.to_dicts()} == {
        ("ETF", "not_operating_company_in_edgar"), ("OLD", "stale"), ("IDX", "implausible_dollar_volume")}
    with pytest.raises(ValueError):
        universe_membership(rk, 3, {"AAA", "BBB"})                     # not enough eligible issues


def test_sec_deny_list_rules() -> None:
    cache = {"OPCO": {"status": "ok", "entity_type": "operating", "sic": "3571"},
             "FUNDX": {"status": "ok", "entity_type": "other", "sic": None},
             "GLD": {"status": "ok", "entity_type": "operating", "sic": "6221"},
             "GONE": {"status": "not_in_edgar_current"},                       # renamed/acquired: presumed operating
             "SPYX": {"status": "not_in_edgar_current"}}
    d = sec_deny_list(cache, {"SPYX", "QQQ"}, {"6221"}, {"TVIX"})
    assert d == {"SPYX": "sec_fund_or_etf_list", "QQQ": "sec_fund_or_etf_list", "FUNDX": "non_operating_in_edgar",
                 "GLD": "excluded_sic_6221", "TVIX": "documented_etn"}
    assert "GONE" not in d and "OPCO" not in d


def test_universe_deny_list_mode_keeps_companies_unknown_to_edgar() -> None:
    full = [d for d in session_dates() if date(2018, 1, 2) <= d <= date(2020, 12, 31)]
    frames = [assign_segments(_bars(t, full, 10.0, v), 90)
              for t, v in (("AAA", 5e6), ("GONE", 6e6), ("ETF", 9e6), ("BBB", 4e6))]
    rk = ranking_table(pl.concat(frames).lazy(), (2020, 2020), 252, 252, 1e11, 10)
    v1, _ = universe_membership(rk, 2, {"AAA", "BBB"})                   # v1 allow-list drops GONE
    v2, excl = universe_membership(rk, 2, None, {"ETF": "sec_fund_or_etf_list"})
    assert v1["ticker"].to_list() == ["AAA", "BBB"]
    assert v2["ticker"].to_list() == ["GONE", "AAA"]
    assert {(r["ticker"], r["reason"]) for r in excl.to_dicts()} == {("ETF", "sec_fund_or_etf_list")}
    with pytest.raises(ValueError):
        universe_membership(rk, 2, {"AAA"}, {"ETF": "x"})                # allow-list and deny-list are exclusive


def test_parse_prices_uppercases_ticker() -> None:
    raw = pl.DataFrame({"ticker": ["nvda"], "raw_date": ["2020-01-02"], **{f"raw_{c}": ["1"] for c in
                        ("open", "high", "low", "close", "volume", "adj_close")}}).lazy()
    assert parse_prices(raw).collect()["ticker"].to_list() == ["NVDA"]


def test_news_mapping_and_class_rules() -> None:
    master = pl.DataFrame({"security_id": ["NET#0", "NET#1"], "ticker": ["NET", "NET"],
                           "valid_from": [date(2010, 1, 4), date(2019, 9, 13)],
                           "valid_to": [date(2018, 2, 28), date(2023, 12, 28)]})
    staged = pl.DataFrame({
        "row_in_file": [1, 2, 3, 4, 5],
        "symbol": ["NET", "NET", "NET", "OTHER", "NET"],
        "raw_date": ["2015-03-04 00:00:00 UTC", "2020-05-01 00:00:00 UTC", "2020-05-01 13:45:10 UTC",
                     "2020-05-01 00:00:00 UTC", "2019-01-01 00:00:00 UTC"],
        "title": ["a", "b", "c", "d", "e"], "url": ["u1", "u2", "u3", "u4", "u5"], "publisher": [None] * 5,
    }).lazy()
    cfg = {"class_map": {"midnight_placeholder": "date_only_lagged", "round_hour": "date_only_lagged",
                         "clock_time": "unverified_research_only"}, "date_semantics_validated": True}
    n = canonical_news(staged, master, cfg, datetime(2026, 12, 16, tzinfo=timezone.utc), "snap")
    d = {r["row_in_file"]: r for r in n.to_dicts()}
    assert 4 not in d                                         # not a universe ticker
    assert d[1]["security_id"] == "NET#0" and d[2]["security_id"] == "NET#1"
    assert d[5]["security_id"] is None                        # date in the gap between segments -> unmapped
    assert d[2]["timestamp_class"] == "date_only_lagged" and d[2]["provider_published_at"] is None
    assert d[3]["timestamp_class"] == "unverified_research_only" and d[3]["provider_published_at"] is not None
    assert d[1]["first_observed_at"] is None                  # never back-filled
    validate(n, NEWS_SCHEMA, "news")


def test_coverage_rows() -> None:
    c = coverage_intervals(["B#0", "A#0"], {"start": "2009-04-08", "end": "2023-12-28", "status": "covered",
                                            "timestamp_classes": ["date_only_lagged"]}, "src")
    assert c["security_id"].to_list() == ["A#0", "B#0"] and set(c["status"]) == {"covered"}
    assert set(c["timestamp_classes"]) == {"date_only_lagged"}


def test_segment_gap_threshold_is_strict() -> None:
    a, b = date(2020, 1, 2), date(2020, 4, 1)              # exactly 90 calendar days
    seg = assign_segments(_bars("X", [a, b]), 90)
    assert seg["security_id"].n_unique() == 1
    seg2 = assign_segments(_bars("X", [a, date(2020, 4, 2)]), 90)   # 91 days -> new segment
    assert seg2["security_id"].n_unique() == 2
