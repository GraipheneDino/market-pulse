"""Audit staged FNSPID news (all staged files). Writes CSV/JSON to reports/phase1/.

Covers: schema/nulls, timestamp classes (by file, year, publisher), time-of-day structure,
DST-signature timezone test, date anomalies, coverage by year, content completeness,
exact/near duplicates, cross-file overlap, ticker-mapping quality, A/B/C classification counts.

No article text or headlines are written to any output.
Run: .venv/Scripts/python -I scripts/phase1/audit_fnspid_news.py
"""

from __future__ import annotations

import json
import random
import sys
from datetime import date, datetime, timezone
from pathlib import Path

import numpy as np
import polars as pl

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from marketpulse.audit.dedup import near_duplicate_pairs  # noqa: E402
from marketpulse.audit.timestamps import classify_expr, instant_expr, source_date_expr  # noqa: E402

SNAPSHOT = "hf-bf9189c41527"
STAGED = ROOT / "data" / "staged" / "fnspid_news" / SNAPSHOT
OUT = ROOT / "reports" / "phase1"
PRICE_SUMMARY = OUT / "fnspid_price_ticker_summary.csv"
DATASET_START, DATASET_END = date(1999, 1, 1), date(2023, 12, 31)
SNAPSHOT_RETRIEVAL_DATE = date(2024, 1, 9)  # zip/HF commit timestamps; upper bound on plausibility
SEED = 20261216


def w(df: pl.DataFrame, name: str) -> None:
    df.write_csv(OUT / f"fnspid_news_{name}.csv")


def base() -> pl.LazyFrame:
    lf = pl.scan_parquet(str(STAGED / "*" / "part-*.parquet"))
    return lf.with_columns(
        ts_class=classify_expr("raw_date"),
        instant=instant_expr("raw_date"),
        sdate=source_date_expr("raw_date"),
    ).with_columns(
        year=pl.col("sdate").dt.year(),
        hour=pl.col("instant").dt.hour(),
        minute=pl.col("instant").dt.minute(),
        second=pl.col("instant").dt.second(),
        weekend=pl.col("sdate").dt.weekday() >= 6,
        ny_dst=pl.col("instant").dt.convert_time_zone("America/New_York").dt.dst_offset() > pl.duration(seconds=0),
        title_norm=pl.col("title").str.to_lowercase().str.replace_all(r"[^0-9a-z]+", " ").str.strip_chars(),
        url_norm=pl.col("url").str.to_lowercase().str.replace(r"^https?://(www\.)?", "")
        .str.replace(r"[?#].*$", "").str.strip_chars_end("/"),
    )


def collect(lf: pl.LazyFrame) -> pl.DataFrame:
    return lf.collect(engine="streaming")


def dst_signature(lf: pl.LazyFrame, min_n: int = 2000) -> pl.DataFrame:
    """Per publisher: best circular shift k aligning EST hour-histogram to EDT hour-histogram.

    If stored hours are true UTC of local-clock-driven publishing, EST hours sit +1 vs EDT (k=+1).
    If stored hours are a fixed-offset clock mislabelled as UTC (e.g. ET), k=0.
    """
    h = collect(lf.filter(pl.col("ts_class") == "clock_time")
                .group_by("publisher", "ny_dst", "hour").len())
    rows = []
    for pub, g in h.group_by("publisher"):
        edt = np.zeros(24)
        est = np.zeros(24)
        for r in g.iter_rows(named=True):
            (edt if r["ny_dst"] else est)[r["hour"]] += r["len"]
        if edt.sum() < min_n or est.sum() < min_n:
            continue
        a, b = edt / edt.sum(), est / est.sum()
        corr = {k: float(np.corrcoef(np.roll(a, k), b)[0, 1]) for k in range(-3, 4)}
        best = max(corr, key=lambda k: corr[k])
        rows.append({"publisher": pub[0], "n_edt": int(edt.sum()), "n_est": int(est.sum()), "best_shift_hours": best,
                     "corr_best": round(corr[best], 4), "corr_k0": round(corr[0], 4), "corr_k1": round(corr[1], 4),
                     "interpretation": {1: "consistent_with_true_utc", 0: "consistent_with_fixed_offset_clock"}
                     .get(best, "inconclusive"),
                     "edt_peak_hour_utc": int(a.argmax()), "est_peak_hour_utc": int(b.argmax())})
    return pl.DataFrame(rows).sort("n_edt", descending=True) if rows else pl.DataFrame()


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    lf = base()
    files = sorted(p.name for p in STAGED.iterdir() if p.is_dir())
    staging = {f: json.loads((STAGED / f / "_staging.json").read_text()) for f in files}
    summary: dict[str, object] = {"generated_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                                  "snapshot": SNAPSHOT, "files": files, "staging": staging}

    # A. schema / nulls
    cols = ["raw_date", "title", "symbol", "url", "publisher", "author"]
    overview = collect(lf.group_by("file").agg(
        rows=pl.len(),
        **{f"{c}_null": pl.col(c).is_null().sum() for c in cols},
        article_null=pl.col("article_null").sum(),
        **{f"{s}_null": pl.col(f"{s}_null").sum() for s in
           ("lsa_summary", "luhn_summary", "textrank_summary", "lexrank_summary")},
        sdate_min=pl.col("sdate").min(), sdate_max=pl.col("sdate").max(),
    )).sort("file")
    w(overview, "file_overview")

    # B. timestamp classes
    cls_file = collect(lf.group_by("file", "ts_class").len()).sort("file", "ts_class")
    w(cls_file, "ts_class_by_file")
    w(collect(lf.group_by("file", "year", "ts_class").len()).sort("file", "year", "ts_class"), "ts_class_by_year")
    top_pubs = collect(lf.group_by("publisher").len().sort("len", descending=True).head(40))["publisher"]
    w(collect(lf.filter(pl.col("publisher").is_in(top_pubs.to_list()) | pl.col("publisher").is_null())
              .group_by("file", "publisher", "ts_class").len()).sort("file", "publisher", "ts_class"),
      "ts_class_by_publisher")

    # C. time-of-day structure for records carrying a time
    timed = lf.filter(pl.col("ts_class").is_in(["clock_time", "round_hour"]))
    w(collect(timed.group_by("file", "ts_class", "hour").len()).sort("file", "ts_class", "hour"), "hour_hist_utc")
    tod = collect(timed.group_by("file").agg(
        n=pl.len(), second_zero=(pl.col("second") == 0).sum(), minute_zero=(pl.col("minute") == 0).sum(),
        minute_and_second_zero=((pl.col("minute") == 0) & (pl.col("second") == 0)).sum(),
        distinct_times=pl.col("instant").dt.time().n_unique()))
    w(tod, "time_of_day_structure")

    # D. DST signature
    sig = dst_signature(lf)
    if sig.height:
        w(sig, "dst_signature_by_publisher")
    allsig = dst_signature(lf.with_columns(publisher=pl.lit("__ALL__")), min_n=1)
    summary["dst_signature_all_publishers"] = allsig.to_dicts()

    # E. date anomalies
    anomalies = collect(lf.group_by("file").agg(
        before_1999=(pl.col("sdate") < DATASET_START).sum(),
        after_2023=(pl.col("sdate") > DATASET_END).sum(),
        after_snapshot_date=(pl.col("sdate") > SNAPSHOT_RETRIEVAL_DATE).sum(),
        weekend_date=pl.col("weekend").sum(),
        weekend_date_placeholder=(pl.col("weekend") & (pl.col("ts_class") == "midnight_placeholder")).sum(),
    ))
    w(anomalies, "date_anomalies")

    # F/G. coverage + completeness by year
    cov = collect(lf.group_by("file", "year").agg(
        rows=pl.len(), symbols=pl.col("symbol").n_unique(), publishers=pl.col("publisher").n_unique(),
        article_present=(~pl.col("article_null")).sum(),
        lsa_present=(~pl.col("lsa_summary_null")).sum(), luhn_present=(~pl.col("luhn_summary_null")).sum(),
        textrank_present=(~pl.col("textrank_summary_null")).sum(),
        lexrank_present=(~pl.col("lexrank_summary_null")).sum(),
        url_present=pl.col("url").is_not_null().sum(), publisher_present=pl.col("publisher").is_not_null().sum(),
    )).sort("file", "year")
    w(cov, "coverage_completeness_by_year")
    w(collect(lf.filter(pl.col("publisher").is_in(top_pubs.to_list()))
              .group_by("file", "publisher").agg(rows=pl.len(), article_present=(~pl.col("article_null")).sum(),
                                                 first=pl.col("sdate").min(), last=pl.col("sdate").max(),
                                                 symbols=pl.col("symbol").n_unique()))
      .sort("rows", descending=True), "publisher_coverage")
    w(collect(lf.group_by("file", "ts_class").agg(rows=pl.len(), article_present=(~pl.col("article_null")).sum())),
      "completeness_by_ts_class")

    # H. duplicates
    def n_dup(keys: list[str], by_file: bool = True) -> pl.DataFrame:
        g = ["file"] if by_file else []
        return collect(lf.group_by(*g, *keys).agg(n=pl.len()).group_by(*g).agg(
            rows=pl.col("n").sum(), groups=pl.len(), dup_groups=(pl.col("n") > 1).sum(),
            rows_in_dup_groups=pl.col("n").filter(pl.col("n") > 1).sum()))

    dup = {
        "exact_record": n_dup(["raw_date", "title", "symbol", "url", "publisher"]),
        "url_symbol": n_dup(["url_norm", "symbol"]),
        "title_symbol_date": n_dup(["title_norm", "symbol", "sdate"]),
        "url_any_symbol": n_dup(["url_norm"]),
        "title_norm_any": n_dup(["title_norm"]),
    }
    dup_rows = []
    for k, d in dup.items():
        for r in d.to_dicts():
            dup_rows.append({"key": k, **r})
    w(pl.DataFrame(dup_rows), "duplicates")
    body_dup = collect(lf.filter(~pl.col("article_null")).group_by("article_hash").agg(
        n=pl.len(), urls=pl.col("url_norm").n_unique()).select(
        bodies=pl.len(), dup_body_groups=(pl.col("n") > 1).sum(),
        body_groups_spanning_multiple_urls=(pl.col("urls") > 1).sum()))
    summary["body_duplicates"] = body_dup.to_dicts()[0]
    multi = collect(lf.group_by("url_norm").agg(n_symbols=pl.col("symbol").n_unique())
                    .group_by("n_symbols").len().sort("n_symbols"))
    w(multi, "symbols_per_url")
    if len(files) > 1:
        per = collect(lf.select("file", "url_norm").unique().group_by("url_norm").agg(nf=pl.col("file").n_unique())
                      .select(urls=pl.len(), urls_in_multiple_files=(pl.col("nf") > 1).sum()))
        summary["cross_file_url_overlap"] = per.to_dicts()[0]

    # I. near-duplicate estimate on a reproducible sample of titles
    random.seed(SEED)
    sample = collect(lf.filter(pl.col("year") == 2020).select("title").drop_nulls()
                     .with_row_index("i").filter(pl.col("i") % 97 == 0).head(30000))["title"].to_list()
    pairs = near_duplicate_pairs(sample, threshold=0.8)
    exact_norm = sum(1 for _, _, s in pairs if s >= 0.999)
    involved = {i for p in pairs for i in p[:2]}
    summary["near_duplicate_sample"] = {
        "stratum": "year==2020, every 97th titled row, first 30000", "n_titles": len(sample),
        "threshold_jaccard_word_bigrams": 0.8, "status": "PROPOSED threshold (D-030), not validated",
        "pairs": len(pairs), "pairs_exact_after_normalisation": exact_norm,
        "titles_in_any_pair": len(involved), "share_titles_in_any_pair": round(len(involved) / max(1, len(sample)), 4)}

    # J. ticker mapping
    px = pl.read_csv(PRICE_SUMMARY, try_parse_dates=True).select(
        pl.col("ticker").alias("symbol"), pl.col("first_date").alias("px_first"), pl.col("last_date").alias("px_last"))
    mapped = lf.join(px.lazy(), on="symbol", how="left").with_columns(
        sym_format_ok=pl.col("symbol").str.contains(r"^[A-Z][A-Z0-9.\-]{0,9}$").fill_null(False),
        in_price=pl.col("px_first").is_not_null(),
        in_price_window=(pl.col("sdate") >= pl.col("px_first")) & (pl.col("sdate") <= pl.col("px_last")),
        multi_char=pl.col("symbol").str.len_chars() > 1,
    )
    tmap = collect(mapped.group_by("file").agg(
        rows=pl.len(), symbol_null=pl.col("symbol").is_null().sum(), sym_format_ok=pl.col("sym_format_ok").sum(),
        symbol_has_price_file=pl.col("in_price").sum(),
        date_within_price_coverage=pl.col("in_price_window").fill_null(False).sum(),
        date_after_price_last=(pl.col("sdate") > pl.col("px_last")).fill_null(False).sum(),
        date_before_price_first=(pl.col("sdate") < pl.col("px_first")).fill_null(False).sum(),
        multi_char_rows=pl.col("multi_char").fill_null(False).sum(),
        title_mentions_symbol_multichar=(pl.col("title_mentions_symbol") & pl.col("multi_char")).fill_null(False).sum(),
        article_rows_multichar=(~pl.col("article_null") & pl.col("multi_char")).fill_null(False).sum(),
        article_mentions_symbol_multichar=(pl.col("article_mentions_symbol") & pl.col("multi_char")).fill_null(False).sum(),
        distinct_symbols=pl.col("symbol").n_unique(),
    ))
    w(tmap, "ticker_mapping")
    w(collect(mapped.filter(~pl.col("in_price")).group_by("symbol").len().sort("len", descending=True).head(50)),
      "symbols_without_price_file_top50")

    # K. PRD classification (rules v0, PROPOSED): see reports/FNSPID_AUDIT_REPORT.md
    prd = collect(mapped.with_columns(
        prd_class=pl.when(pl.col("ts_class").is_in(["missing", "malformed"]) | (pl.col("sdate") < DATASET_START)
                          | (pl.col("sdate") > SNAPSHOT_RETRIEVAL_DATE) | pl.col("symbol").is_null()
                          | ~pl.col("in_price"))
        .then(pl.lit("C_unresolved"))
        .when(pl.col("ts_class") == "clock_time").then(pl.lit("A_candidate_unverified_convention"))
        .otherwise(pl.lit("B_date_level"))
    ).group_by("file", "prd_class").len()).sort("file", "prd_class")
    w(prd, "prd_classification")
    summary["prd_classification"] = prd.to_dicts()
    summary["ts_class_by_file"] = cls_file.to_dicts()
    summary["overview"] = overview.to_dicts()
    summary["time_of_day_structure"] = tod.to_dicts()
    summary["date_anomalies"] = anomalies.to_dicts()
    summary["ticker_mapping"] = tmap.to_dicts()
    (OUT / "fnspid_news_audit_summary.json").write_text(json.dumps(summary, indent=2, default=str) + "\n",
                                                        encoding="utf-8")
    print("done", [f["rows"] for f in summary["overview"]])  # type: ignore[index]
    return 0


if __name__ == "__main__":
    sys.exit(main())
