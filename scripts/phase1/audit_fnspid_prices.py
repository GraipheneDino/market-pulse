"""FNSPID price archive: stage (raw strings preserved) and audit daily OHLCV.

Reads data/raw/fnspid/<snapshot>/Stock_price/full_history.zip WITHOUT extracting it to disk,
writes staged Parquet parts (one ticker never spans parts), and produces:

  reports/phase1/fnspid_price_audit_summary.json
  reports/phase1/fnspid_price_ticker_summary.csv
  reports/phase1/fnspid_price_ticker_year.csv
  reports/phase1/fnspid_price_known_splits.csv
  reports/phase1/fnspid_price_dividend_probe.csv

Target VALUES are never computed or summarised; only constructability counts (D-015).
Run:  .venv/Scripts/python -I scripts/phase1/audit_fnspid_prices.py
"""

from __future__ import annotations

import hashlib
import io
import json
import sys
import zipfile
from datetime import date, datetime, timezone
from pathlib import Path

import polars as pl
import pyarrow.csv as pacsv

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from marketpulse.audit.corporate_actions import (  # noqa: E402
    KNOWN_SPLITS,
    adj_ratio_step_expr,
    classify_split_behaviour,
    split_like_jump_expr,
)
from marketpulse.audit.ohlc import add_constructability, ohlc_flags, row_valid_expr  # noqa: E402
from marketpulse.core.calendar import CALENDAR_START, session_dates  # noqa: E402

SNAPSHOT = "hf-bf9189c41527"
ZIP = ROOT / "data" / "raw" / "fnspid" / SNAPSHOT / "Stock_price" / "full_history.zip"
STAGED = ROOT / "data" / "staged" / "fnspid_prices" / SNAPSHOT
OUT = ROOT / "reports" / "phase1"
EXPECTED_HEADER = ["date", "volume", "open", "high", "low", "close", "adj close"]
BATCH = 400
RAW_COLS = ["raw_date", "raw_volume", "raw_open", "raw_high", "raw_low", "raw_close", "raw_adj_close"]


def stage() -> dict[str, object]:
    STAGED.mkdir(parents=True, exist_ok=True)
    z = zipfile.ZipFile(ZIP)
    names = sorted(i.filename for i in z.infolist()
                   if i.filename.startswith("full_history/") and i.filename.lower().endswith(".csv"))
    skipped = [i.filename for i in z.infolist() if i.filename.startswith("__MACOSX/")]
    header_issues: list[dict[str, object]] = []
    header_variants: dict[str, int] = {}
    rows_in = 0
    parts = []
    for p, start in enumerate(range(0, len(names), BATCH)):
        frames = []
        for name in names[start:start + BATCH]:
            raw = z.read(name)
            ticker = name.removeprefix("full_history/").removesuffix(".csv")
            hdr = raw.split(b"\n", 1)[0].decode("utf-8", "replace").strip().split(",")
            if sorted(hdr) != sorted(EXPECTED_HEADER):   # columns are mapped BY NAME, not position
                header_issues.append({"file": name, "header": hdr})
                continue
            variant = ",".join(hdr)
            header_variants[variant] = header_variants.get(variant, 0) + 1
            n_lines = raw.count(b"\n") - 1 + (0 if raw.endswith(b"\n") else 1)
            tbl = pacsv.read_csv(io.BytesIO(raw), convert_options=pacsv.ConvertOptions(
                column_types={c: "string" for c in EXPECTED_HEADER}, strings_can_be_null=False))
            if tbl.num_rows != n_lines:
                header_issues.append({"file": name, "issue": "row_count_mismatch",
                                      "lines": n_lines, "parsed": tbl.num_rows})
            rows_in += tbl.num_rows
            frames.append(pl.from_arrow(tbl).rename(dict(zip(EXPECTED_HEADER, RAW_COLS)))
                          .select(RAW_COLS)
                          .with_columns(ticker=pl.lit(ticker), source_file=pl.lit(name),
                                        header_variant=pl.lit(variant),
                                        source_row=pl.int_range(pl.len(), dtype=pl.Int64)))
        part = STAGED / f"part-{p:03d}.parquet"
        pl.concat(frames).write_parquet(part)
        parts.append(part)
    return {"files_csv": len(names), "macosx_entries_skipped": len(skipped), "header_issues": header_issues,
            "header_variants": header_variants, "rows_in": rows_in, "parts": [str(x.relative_to(ROOT)) for x in parts]}


def audit_part(path: Path, sessions: pl.DataFrame) -> tuple[pl.DataFrame, pl.DataFrame, pl.DataFrame]:
    df = pl.read_parquet(path).with_columns(
        session_date=pl.col("raw_date").str.strptime(pl.Date, "%Y-%m-%d", strict=False),
        **{c: pl.col(f"raw_{c}").cast(pl.Float64, strict=False)
           for c in ("open", "high", "low", "close", "volume")},
        adj_close=pl.col("raw_adj_close").cast(pl.Float64, strict=False),
    ).with_columns(
        f_date_unparseable=pl.col("session_date").is_null(),
        f_numeric_unparseable=pl.any_horizontal(
            [(pl.col(f"raw_{c}") != "") & pl.col(c).is_null() for c in ("open", "high", "low", "close", "volume")]),
        f_empty_field=pl.any_horizontal([pl.col(c) == "" for c in RAW_COLS]),
    ).with_columns(
        # column-semantics sanity: share volumes are whole numbers (guards against position swaps)
        f_volume_non_integer=((pl.col("volume") - pl.col("volume").round(0)).abs() > 1e-9).fill_null(False),
    )
    df = df.sort(["ticker", "session_date", "source_row"])
    df = df.join(sessions, on="session_date", how="left").with_columns(
        f_on_calendar=pl.col("xnys_prev_session").is_not_null() | pl.col("is_first_calendar_session"),
        f_pre_calendar=pl.col("session_date") < date.fromisoformat(CALENDAR_START),
        f_duplicate_date=pl.col("session_date").is_duplicated().over("ticker"),
    ).with_columns(pl.col("is_first_calendar_session").fill_null(False), pl.col("f_on_calendar").fill_null(False))
    df = ohlc_flags(df)
    df = df.with_columns(row_valid=row_valid_expr(), f_split_like_jump=split_like_jump_expr(),
                         f_adj_ratio_step=adj_ratio_step_expr(),
                         f_adj_eq_close=(pl.col("adj_close") == pl.col("close")).fill_null(False))
    df = add_constructability(df)

    flag_cols = [c for c in df.columns if c.startswith("f_")] + ["row_valid", "can_range", "can_gap",
                                                                  "gap_blocked_by_missing_prev_session"]
    agg = [pl.len().alias("rows")] + [pl.col(c).sum().alias(c) for c in flag_cols]
    by_ticker = df.group_by("ticker").agg(
        *agg, header_variant=pl.col("header_variant").first(), first_date=pl.col("session_date").min(), last_date=pl.col("session_date").max(),
        n_unique_on_calendar=pl.col("session_date").filter(pl.col("f_on_calendar")).n_unique(),
    )
    by_ticker_year = df.group_by("ticker", pl.col("session_date").dt.year().alias("year")).agg(*agg)
    probes = df.filter(pl.col("ticker").is_in(sorted({k.ticker for k in KNOWN_SPLITS} | {"KO", "CAT", "JNJ"})))
    probes = probes.select("ticker", "session_date", "open", "high", "low", "close", "adj_close", "volume",
                           "f_adj_ratio_step", "f_split_like_jump")
    return by_ticker, by_ticker_year, probes


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    started = datetime.now(timezone.utc).isoformat(timespec="seconds")
    st = stage()
    sd = session_dates()
    sessions = pl.DataFrame({"session_date": list(sd), "xnys_prev_session": [None, *sd[:-1]]},
                            schema={"session_date": pl.Date, "xnys_prev_session": pl.Date}).with_columns(
        is_first_calendar_session=pl.col("xnys_prev_session").is_null())
    bt, bty, pr = [], [], []
    for part in sorted(STAGED.glob("part-*.parquet")):
        a, b, c = audit_part(part, sessions)
        bt.append(a), bty.append(b), pr.append(c)
    by_ticker = pl.concat(bt).sort("ticker")
    by_ticker_year = pl.concat(bty).sort("ticker", "year")
    probes = pl.concat(pr).sort("ticker", "session_date")

    # Missing XNYS sessions between first and last date (no filling, count only).
    sess = pl.Series(list(sd), dtype=pl.Date)
    exp = [int(((sess >= f) & (sess <= l)).sum()) if f is not None else 0
           for f, l in zip(by_ticker["first_date"], by_ticker["last_date"])]
    by_ticker = by_ticker.with_columns(expected_sessions=pl.Series(exp)).with_columns(
        missing_sessions=pl.col("expected_sessions") - pl.col("n_unique_on_calendar"))
    by_ticker.write_csv(OUT / "fnspid_price_ticker_summary.csv")
    by_ticker_year.write_csv(OUT / "fnspid_price_ticker_year.csv")

    # Known-split probes: is the documented split visible as a price jump in OHLC?
    ks_rows = []
    for k in KNOWN_SPLITS:
        t = probes.filter(pl.col("ticker") == k.ticker)
        row = t.filter(pl.col("session_date") == k.ex_date)
        prev = t.filter(pl.col("session_date") < k.ex_date).tail(1)
        if row.is_empty() or prev.is_empty():
            ks_rows.append({"ticker": k.ticker, "ex_date": str(k.ex_date), "split": k.ratio_new_per_old,
                            "open_over_prev_close": None, "verdict": "missing", "reference": k.reference})
            continue
        r = row["open"][0] / prev["close"][0]
        kr = (row["adj_close"][0] / row["close"][0]) / (prev["adj_close"][0] / prev["close"][0])
        ks_rows.append({"ticker": k.ticker, "ex_date": str(k.ex_date), "split": k.ratio_new_per_old,
                        "prev_session": str(prev["session_date"][0]),
                        "open_over_prev_close": round(r, 6), "adj_ratio_change": round(kr, 6),
                        "verdict": classify_split_behaviour(r, k.ratio_new_per_old), "reference": k.reference})
    pl.DataFrame(ks_rows).write_csv(OUT / "fnspid_price_known_splits.csv")

    # Dividend probe: adj/close ratio step counts per year for dividend payers.
    div = (probes.filter(pl.col("ticker").is_in(["KO", "CAT", "JNJ"]))
           .group_by("ticker", pl.col("session_date").dt.year().alias("year"))
           .agg(rows=pl.len(), adj_ratio_steps=pl.col("f_adj_ratio_step").sum(),
                adj_eq_close_rows=(pl.col("adj_close") == pl.col("close")).sum())
           .sort("ticker", "year"))
    div.write_csv(OUT / "fnspid_price_dividend_probe.csv")

    tot = by_ticker.select([pl.col(c).sum() for c in by_ticker.columns
                            if c not in ("ticker", "first_date", "last_date", "header_variant")]).to_dicts()[0]
    summary = {
        "generated_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"), "started_utc": started,
        "snapshot": SNAPSHOT, "source_zip": str(ZIP.relative_to(ROOT)),
        "source_zip_sha256": hashlib.sha256(ZIP.read_bytes()).hexdigest(),
        "staging": st,
        "row_conservation": {"rows_in": st["rows_in"], "rows_audited": int(tot["rows"]),
                             "holds": st["rows_in"] == int(tot["rows"])},
        "tickers": by_ticker.height,
        "date_min": str(by_ticker["first_date"].min()), "date_max": str(by_ticker["last_date"].max()),
        "tickers_last_date_before_2023_12_01": int((by_ticker["last_date"] < date(2023, 12, 1)).sum()),
        "tickers_first_date_after_2019": int((by_ticker["first_date"] > date(2019, 12, 31)).sum()),
        "tickers_with_lt_252_rows": int((by_ticker["rows"] < 252).sum()),
        "tickers_adj_close_always_equal_close": int((by_ticker["f_adj_eq_close"] == by_ticker["rows"]).sum()),
        "totals": {k: int(v) for k, v in tot.items()},
        "calendar": {"library": "exchange_calendars XNYS", "start": CALENDAR_START},
        "notes": ["Target values are not computed (D-015). can_range/can_gap are constructability counts.",
                  "row_valid uses the PROPOSED D-008 rule with relative tolerance 1e-6 for OHLC ordering."],
    }
    (OUT / "fnspid_price_audit_summary.json").write_text(json.dumps(summary, indent=2, default=str) + "\n",
                                                          encoding="utf-8")
    print(json.dumps({k: summary[k] for k in ("row_conservation", "tickers", "date_min", "date_max")}, default=str))
    return 0


if __name__ == "__main__":
    sys.exit(main())
