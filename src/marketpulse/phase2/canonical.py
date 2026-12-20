"""FNSPID -> canonical Phase 2 tables (D-014, D-033, D-034, D-036, D-039, D-044).

All functions are pure over Polars frames/lazy frames. Raw source strings are carried through
(`raw_*` columns); parsed values are new columns. No row is silently dropped: every filter is
counted by the caller.
"""

from __future__ import annotations

from datetime import date, datetime
from typing import Any

import polars as pl

from marketpulse.audit.corporate_actions import adj_ratio_step_expr, split_like_jump_expr
from marketpulse.audit.timestamps import classify_expr, instant_expr, source_date_expr
from marketpulse.core.calendar import session_dates

UTC_DT = pl.Datetime("us", "UTC")


def parse_prices(staged: pl.LazyFrame) -> pl.LazyFrame:
    """Parse raw strings into new columns. `ticker` is canonicalised to upper case (259 archive files have
    lower-case names, e.g. nvda.csv, with no case collisions); the original name stays in `source_file`."""
    return staged.with_columns(
        ticker=pl.col("ticker").str.to_uppercase(),
        session_date=pl.col("raw_date").str.strptime(pl.Date, "%Y-%m-%d", strict=False),
        **{c: pl.col(f"raw_{c}").cast(pl.Float64, strict=False) for c in ("open", "high", "low", "close", "volume")},
        adj_close=pl.col("raw_adj_close").cast(pl.Float64, strict=False),
    )


def assign_segments(df: pl.LazyFrame | pl.DataFrame, gap_days: int) -> Any:
    """security_id = '<ticker>#<segment>'; a new segment starts after a > gap_days calendar-day hole (D-036)."""
    return df.sort("ticker", "session_date").with_columns(
        _gap=(pl.col("session_date") - pl.col("session_date").shift(1)).dt.total_days().over("ticker"),
    ).with_columns(
        segment=(pl.col("_gap") > gap_days).fill_null(False).cast(pl.Int32).cum_sum().over("ticker"),
    ).with_columns(security_id=pl.concat_str([pl.col("ticker"), pl.lit("#"), pl.col("segment").cast(pl.Utf8)])
                   ).drop("_gap")


def security_master(bars: pl.DataFrame) -> pl.DataFrame:
    return (bars.group_by("security_id").agg(ticker=pl.col("ticker").first(), valid_from=pl.col("session_date").min(),
                                             valid_to=pl.col("session_date").max())
            .select("security_id", "ticker", "valid_from", "valid_to").sort("security_id"))


def ranking_table(daily: pl.LazyFrame, years: tuple[int, int], lookback: int, min_valid: int,
                  max_med_dv: float, max_staleness_days: int) -> pl.DataFrame:
    """Per year, every issue with >= min_valid valid rows before the rank date, with its liquidity metric
    and a data-quality exclusion reason (D-014). Only rows with session_date < d0 are used.

    `daily` needs ticker, security_id, session_date, close, volume. d0 = first XNYS session of the year.
    Metric = median(close*volume) over the last `lookback` valid rows (close > 0, volume > 0, finite).
    Reasons: `stale` (last valid row older than d0 - max_staleness_days), `implausible_dollar_volume`.
    """
    sessions = session_dates()
    valid = daily.filter((pl.col("close") > 0) & (pl.col("volume") > 0)
                         & pl.col("close").is_finite() & pl.col("volume").is_finite()).with_columns(
        dv=pl.col("close") * pl.col("volume"))
    out = []
    for y in range(years[0], years[1] + 1):
        d0 = next(d for d in sessions if d >= date(y, 1, 1))
        y_end = max(d for d in sessions if d.year == y)
        r = (valid.filter(pl.col("session_date") < d0)
             .group_by("security_id").agg(ticker=pl.col("ticker").first(), n_valid=pl.len(),
                                          med_dv=pl.col("dv").sort_by("session_date").tail(lookback).median(),
                                          last_obs=pl.col("session_date").max())
             .filter(pl.col("n_valid") >= min_valid).collect(engine="streaming"))
        stale_before = pl.lit(d0) - pl.duration(days=max_staleness_days)
        out.append(r.with_columns(
            year=pl.lit(y), rank_date=pl.lit(d0), start_date=pl.lit(d0), end_date=pl.lit(y_end),
            quality_reason=pl.when(pl.col("last_obs") < stale_before).then(pl.lit("stale"))
            .when(pl.col("med_dv") > max_med_dv).then(pl.lit("implausible_dollar_volume")).otherwise(None)))
    return pl.concat(out).sort(["year", "med_dv", "security_id"], descending=[False, True, False])


def sec_deny_list(entity_cache: dict[str, Any], fund_symbols: set[str], exclude_sic: set[str],
                  etn_tickers: set[str]) -> dict[str, str]:
    """D-014v2 deny-list: ticker -> exclusion reason. Every ticker NOT returned is presumed an operating company.

    Denied when the ticker is (in this order of precedence) on SEC's fund/ETF list, resolvable in EDGAR today as a
    non-operating entity, resolvable with an excluded SIC code (6221 commodity/volatility ETPs), or on the documented
    ETN list. Tickers unknown to EDGAR today (renamed, acquired, delisted) are NOT denied: that is the v1 defect."""
    denied: dict[str, str] = {}
    for t in sorted(fund_symbols):
        denied[t] = "sec_fund_or_etf_list"
    for t, r in sorted(entity_cache.items()):
        if t in denied or r.get("status") != "ok":
            continue
        if r.get("entity_type") != "operating":
            denied[t] = "non_operating_in_edgar"
        elif str(r.get("sic")) in exclude_sic:
            denied[t] = f"excluded_sic_{r.get('sic')}"
    for t in sorted(etn_tickers):
        denied.setdefault(t, "documented_etn")
    return denied


def universe_membership(ranked: pl.DataFrame, top_n: int, eligible_tickers: set[str] | None,
                        denied: dict[str, str] | None = None) -> tuple[pl.DataFrame, pl.DataFrame]:
    """Top-N per year among issues with no quality reason and an acceptable ticker.

    Ticker filter: v1 passes an allow-list `eligible_tickers` (reason `not_operating_company_in_edgar` otherwise);
    v2 (D-014v2) passes a deny-list `denied` {ticker: reason} and leaves `eligible_tickers` None.
    Returns (membership, exclusions above the cut-off: issues ranked ahead of the last member but excluded).
    """
    if denied is not None and eligible_tickers is not None:
        raise ValueError("pass either an allow-list (v1) or a deny-list (v2), not both")
    if denied is not None:
        df = ranked.with_columns(type_reason=pl.col("ticker").replace_strict(denied, default=None, return_dtype=pl.Utf8))
    else:
        df = ranked.with_columns(
            type_reason=pl.when(pl.lit(eligible_tickers is None)).then(None)
            .when(pl.col("ticker").is_in(sorted(eligible_tickers or []))).then(None)
            .otherwise(pl.lit("not_operating_company_in_edgar")))
    df = df.with_columns(reason=pl.coalesce("quality_reason", "type_reason"))
    members, excluded = [], []
    for (y,), g in df.group_by(["year"], maintain_order=True):
        g = g.sort(["med_dv", "security_id"], descending=[True, False])
        ok = g.filter(pl.col("reason").is_null()).head(top_n).with_row_index("rank", offset=1)
        if ok.height < top_n:
            raise ValueError(f"year {y}: only {ok.height} eligible issues for top_n={top_n}")
        cut = ok["med_dv"].min()
        members.append(ok)
        excluded.append(g.filter(pl.col("reason").is_not_null() & (pl.col("med_dv") >= cut)))
    cols = ["year", "rank", "security_id", "ticker", "med_dv", "n_valid", "last_obs", "rank_date", "start_date", "end_date"]
    return pl.concat(members).select(cols), pl.concat(excluded).select(
        "year", "security_id", "ticker", "med_dv", "last_obs", "reason")


def canonical_bars(bars: pl.DataFrame, seam_last_dates: list[date], snapshot_id: str) -> pl.DataFrame:
    """Contract columns + flags. Input: segmented, parsed bars (ticker, security_id, OHLCV, adj_close, raw_*)."""
    df = bars.sort("security_id", "session_date").with_columns(_t=pl.col("ticker"), ticker=pl.col("security_id"))
    same = (pl.col("security_id") == pl.col("security_id").shift(1)).fill_null(False)
    df = df.with_columns(
        basis_break_before=same & pl.col("session_date").shift(1).is_in(seam_last_dates).fill_null(False),
        _jump=split_like_jump_expr(),
        _adjstep=adj_ratio_step_expr(),
    ).with_columns(
        adjustment_verified=~(pl.col("_jump") & ~pl.col("basis_break_before")),
        dividend_ex=pl.col("_adjstep") & ~pl.col("basis_break_before"),
        split_event=pl.lit(False),
        source_timestamp=pl.lit(None, dtype=UTC_DT),
        source_snapshot_id=pl.lit(snapshot_id),
        open_split=pl.col("open"), high_split=pl.col("high"), low_split=pl.col("low"), close_split=pl.col("close"),
        unexplained_split_like_jump=pl.col("_jump") & ~pl.col("basis_break_before"),
    ).with_columns(ticker=pl.col("_t"))
    keep = ["security_id", "ticker", "session_date", "open_split", "high_split", "low_split", "close_split", "volume",
            "adjustment_verified", "basis_break_before", "split_event", "dividend_ex", "source_timestamp",
            "source_snapshot_id", "unexplained_split_like_jump", "adj_close",
            "raw_date", "raw_open", "raw_high", "raw_low", "raw_close", "raw_volume", "raw_adj_close", "source_file"]
    return df.select(keep)


def canonical_news(staged: pl.LazyFrame, master: pl.DataFrame, cfg: dict[str, Any], ingested_at: datetime,
                   snapshot_id: str) -> pl.DataFrame:
    """Ticker-tagged FNSPID records of universe tickers, mapped to issue segments by date (D-036, D-039)."""
    tickers = master["ticker"].unique().to_list()
    cmap = cfg["class_map"]
    n = (staged.filter(pl.col("symbol").is_in(tickers))
         .with_columns(ts_class=classify_expr("raw_date"), _inst=instant_expr("raw_date"),
                       source_date=source_date_expr("raw_date"))
         .select(pl.concat_str([pl.lit("fnspid-nasdaq:"), pl.col("row_in_file").cast(pl.Utf8)]).alias("article_id"),
                 "row_in_file", pl.col("symbol").alias("ticker"), "publisher", "title", "url", "raw_date", "ts_class",
                 "_inst", "source_date")
         .collect(engine="streaming"))
    m = n.join(master.select("security_id", "ticker", "valid_from", "valid_to"), on="ticker", how="left").filter(
        (pl.col("source_date") >= pl.col("valid_from")) & (pl.col("source_date") <= pl.col("valid_to")))
    m = m.select("article_id", "security_id")
    n = n.join(m, on="article_id", how="left")
    cls = pl.col("ts_class").replace_strict(cmap, default="unverified_research_only")
    return n.select(
        "article_id", pl.lit("fnspid_nasdaq_exteral_data").alias("source_id"), "security_id",
        pl.lit(None, dtype=pl.Float64).alias("mapping_confidence"),
        pl.col("publisher").cast(pl.Utf8), pl.col("title").cast(pl.Utf8), pl.col("url").cast(pl.Utf8),
        pl.when(cls == "date_only_lagged").then(None).otherwise(pl.col("_inst")).cast(UTC_DT).alias("provider_published_at"),
        pl.lit(None, dtype=UTC_DT).alias("first_observed_at"), pl.lit(None, dtype=pl.Utf8).alias("first_observed_source"),
        pl.lit(ingested_at).cast(UTC_DT).alias("ingested_at"),
        "source_date", pl.lit(bool(cfg["date_semantics_validated"])).alias("source_date_semantics_validated"),
        cls.alias("timestamp_class"), pl.lit(snapshot_id).alias("source_snapshot_id"),
        "raw_date", "ts_class", "ticker", "row_in_file",
    ).sort("article_id")


def coverage_intervals(security_ids: list[str], cov: dict[str, Any], source_id: str) -> pl.DataFrame:
    """One covered interval per issue. `timestamp_classes` lists the predictive classes this source can
    supply: FNSPID supplies date-only news only, so observed/publication-time variants stay coverage_missing."""
    return pl.DataFrame({"source_id": source_id, "security_id": sorted(security_ids),
                         "start_date": date.fromisoformat(str(cov["start"])),
                         "end_date": date.fromisoformat(str(cov["end"])), "status": cov["status"],
                         "timestamp_classes": ",".join(cov["timestamp_classes"])})
