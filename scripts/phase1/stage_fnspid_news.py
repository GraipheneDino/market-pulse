"""Stream an FNSPID news CSV into slim staged Parquet parts (no article bodies stored).

Kept verbatim: raw_date, title, symbol, url, publisher, author, unnamed0 (nasdaq index column).
Derived per row: body/summary null flags and byte lengths, a body hash (Polars xxhash; stable
only within one Polars version -> used only for within-run duplicate grouping), and symbol
mention flags. Bodies themselves are NOT written anywhere (licence rule, D-025).

Row accounting: rows_parsed + rows_rejected_by_parser are reported; the first 50 rejected rows
are logged by line number and column counts only (no text).

Usage: .venv/Scripts/python -I scripts/phase1/stage_fnspid_news.py Stock_news/All_external.csv
"""

from __future__ import annotations

import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import polars as pl
import pyarrow as pa
import pyarrow.csv as pacsv

ROOT = Path(__file__).resolve().parents[2]
SNAPSHOT = "hf-bf9189c41527"
RAW = ROOT / "data" / "raw" / "fnspid" / SNAPSHOT
STAGED = ROOT / "data" / "staged" / "fnspid_news" / SNAPSHOT
LOGS = ROOT / "logs" / "phase1"
EXPECTED = ["Date", "Article_title", "Stock_symbol", "Url", "Publisher", "Author", "Article",
            "Lsa_summary", "Luhn_summary", "Textrank_summary", "Lexrank_summary"]
SUMMARIES = ["Lsa_summary", "Luhn_summary", "Textrank_summary", "Lexrank_summary"]


def _boundary_mention(text_col: str) -> pl.Expr:
    pat = pl.concat_str([pl.lit(r"(?-u:\b)"), pl.col("Stock_symbol").str.replace_all(r"([.\-^$*+?()\[\]{}|\\])", r"\\$1"),
                         pl.lit(r"(?-u:\b)")])
    return pl.col(text_col).str.contains(pat, strict=False)


def main(rel: str) -> int:
    src = RAW / rel
    name = Path(rel).stem
    out_dir = STAGED / name
    out_dir.mkdir(parents=True, exist_ok=True)
    for old in out_dir.glob("part-*.parquet"):
        old.unlink()
    with src.open("rb") as f:
        header = f.readline().decode("utf-8").strip().split(",")
    extra = [c for c in header if c not in EXPECTED]
    missing = [c for c in EXPECTED if c not in header]
    if missing:
        raise SystemExit(f"{rel}: missing expected columns {missing}")

    rejected: list[dict[str, object]] = []

    def on_invalid(row: pacsv.InvalidRow) -> str:
        if len(rejected) < 50:
            rejected.append({"line": row.number, "expected": row.expected_columns, "actual": row.actual_columns,
                             "text_bytes": len((row.text or "").encode())})  # no text: may contain article body
        counts["rejected"] += 1
        return "skip"

    counts = {"parsed": 0, "rejected": 0}
    reader = pacsv.open_csv(
        src,
        read_options=pacsv.ReadOptions(block_size=64 << 20),
        parse_options=pacsv.ParseOptions(newlines_in_values=True, invalid_row_handler=on_invalid),
        convert_options=pacsv.ConvertOptions(column_types={c: pa.string() for c in header}, null_values=[""],
                                             strings_can_be_null=True, quoted_strings_can_be_null=False),
    )
    t0 = time.monotonic()
    part = 0
    for batch in reader:
        df = pl.from_arrow(pa.Table.from_batches([batch]))
        assert isinstance(df, pl.DataFrame)
        n = df.height
        slim = df.select(
            pl.lit(name).alias("file"),
            (pl.int_range(n, dtype=pl.Int64) + counts["parsed"]).alias("row_in_file"),
            pl.col("Unnamed: 0").alias("unnamed0") if "Unnamed: 0" in df.columns else pl.lit(None, pl.Utf8).alias("unnamed0"),
            pl.col("Date").alias("raw_date"),
            pl.col("Article_title").alias("title"),
            pl.col("Stock_symbol").alias("symbol"),
            pl.col("Url").alias("url"),
            pl.col("Publisher").alias("publisher"),
            pl.col("Author").alias("author"),
            pl.col("Article").is_null().alias("article_null"),
            pl.col("Article").str.len_bytes().alias("article_bytes"),
            pl.col("Article").hash(seed=20261216).alias("article_hash"),
            *[pl.col(s).is_null().alias(f"{s.lower()}_null") for s in SUMMARIES],
            _boundary_mention("Article_title").alias("title_mentions_symbol"),
            _boundary_mention("Article").alias("article_mentions_symbol"),
        )
        slim.write_parquet(out_dir / f"part-{part:05d}.parquet")
        counts["parsed"] += n
        part += 1
        if part % 20 == 0:
            print(f"[{name}] parts={part} rows={counts['parsed']:,} rejected={counts['rejected']} "
                  f"{time.monotonic() - t0:.0f}s", flush=True)
    LOGS.mkdir(parents=True, exist_ok=True)
    (LOGS / f"rejected_rows_{name}.json").write_text(json.dumps(rejected, indent=1), encoding="utf-8")
    result = {"file": rel, "header": header, "extra_columns": extra, "rows_parsed": counts["parsed"],
              "rows_rejected_by_parser": counts["rejected"], "parts": part,
              "seconds": round(time.monotonic() - t0, 1),
              "finished_utc": datetime.now(timezone.utc).isoformat(timespec="seconds")}
    (out_dir / "_staging.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps(result))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
