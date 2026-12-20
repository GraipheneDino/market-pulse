"""Phase 2: build canonical FNSPID tables satisfying the Phase 3 input contract.

Inputs: Phase 1 staged Parquet (raw strings preserved). Config: configs/phase2/fnspid_canonical_v1.yaml.
Outputs (gitignored data/curated/...): bars, security master, universe membership, news, coverage.
Reports: reports/phase2/phase2_manifest.json, reports/phase2/validation_summary.json, universe_by_year.csv.

Run: .venv/Scripts/python -I scripts/phase2/build_canonical.py [--config configs/phase2/fnspid_canonical_v2.yaml]

The config selects the universe version: v1 (allow-list of current EDGAR operating companies) or
v2 (D-014v2 deny-list of funds/ETFs/ETNs). Each version writes to its own output and report paths.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
import time
from datetime import date, datetime, timezone
from pathlib import Path

import polars as pl

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from marketpulse.core.config import load_config  # noqa: E402
from marketpulse.core.logging import event, get_logger  # noqa: E402
from marketpulse.datasets.contracts import Phase3Inputs  # noqa: E402
from marketpulse.lineage.manifest import code_version, logical_hash  # noqa: E402
from marketpulse.phase2.canonical import (assign_segments, canonical_bars, canonical_news,  # noqa: E402
                                          coverage_intervals, parse_prices, ranking_table, sec_deny_list,
                                          security_master, universe_membership)

LOG = get_logger("marketpulse.phase2")
CFG_PATH = "configs/phase2/fnspid_canonical_v1.yaml"


def _write(df: pl.DataFrame, rel_dir: str) -> dict[str, object]:
    d = ROOT / rel_dir
    d.mkdir(parents=True, exist_ok=True)
    for old in d.glob("*.parquet"):
        old.unlink()
    df.write_parquet(d / "part-0.parquet")
    return {"path": f"{rel_dir}/part-0.parquet", "rows": df.height, "logical_sha256": logical_hash(df)}


def _sha256(path: Path) -> str | None:
    return hashlib.sha256(path.read_bytes()).hexdigest() if path.is_file() else None


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--config", default=CFG_PATH, help="Phase 2 config (default: universe v1)")
    a = ap.parse_args(argv)
    cfg_path = a.config
    t0 = time.monotonic()
    cfg_l = load_config(cfg_path)
    cfg = cfg_l.data
    out = cfg["outputs"]
    start = date.fromisoformat(cfg["bars_start"])
    seams = [date.fromisoformat(s) for s in cfg["vintage_seam_last_dates"]]
    snap = cfg["source_snapshot_id"]
    gap = int(cfg["identity"]["segment_gap_calendar_days"])
    prices = pl.scan_parquet(str(ROOT / cfg["staged"]["prices"] / "*.parquet"))
    total_rows = prices.select(pl.len()).collect().item()

    # 1. universe (lean columns, from bars_start)
    daily = (parse_prices(prices).filter(pl.col("session_date") >= start)
             .select("ticker", "session_date", "close", "volume").collect(engine="streaming"))
    rows_from_start = daily.height
    daily = assign_segments(daily, gap)
    n_segments = daily["security_id"].n_unique()
    n_tickers = daily["ticker"].n_unique()
    u = cfg["universe"]
    ranked = ranking_table(daily.lazy(), (int(u["years"][0]), int(u["years"][1])), int(u["lookback_valid_sessions"]),
                           int(u["min_valid_sessions"]), float(u["max_median_dollar_volume"]),
                           int(u["max_staleness_calendar_days"]))
    k = int(u["candidates_per_year_for_type_check"])
    cand = sorted(set(ranked.filter(pl.col("quality_reason").is_null()).group_by("year", maintain_order=True)
                      .head(k)["ticker"].to_list()))
    cache_path = ROOT / u["sec_entity_cache"]
    cache = json.loads(cache_path.read_text(encoding="utf-8")) if cache_path.exists() else {}
    missing = [t for t in cand if t not in cache]
    if missing:
        lst = ROOT / "data" / "raw" / "sec" / "candidates.txt"
        lst.parent.mkdir(parents=True, exist_ok=True)
        lst.write_text("\n".join(cand) + "\n", encoding="utf-8")
        print(json.dumps({"status": "BLOCKED", "reason": "SEC entity cache incomplete", "missing": len(missing),
                          "next": f"python -I scripts/phase2/sec_entity_types.py {lst.relative_to(ROOT)}"}))
        return 3
    excl_sic = {str(s) for s in u.get("exclude_sic", [])}
    mode = u["equity_filter"]
    sec_inputs: dict[str, object] = {"entity_cache": {"path": u["sec_entity_cache"], "sha256": _sha256(cache_path)}}
    if mode == "sec_edgar_operating_company":                     # v1 allow-list (D-014)
        eligible: set[str] | None = {t for t, r in cache.items()
                                     if r.get("status") == "ok" and r.get("entity_type") == "operating"
                                     and r.get("sic") and str(r.get("sic")) not in excl_sic}
        denied = None
        n_filter = len(eligible or set())
    elif mode == "sec_deny_list":                                # v2 deny-list (D-014v2)
        mf_path = ROOT / u["sec_fund_list"]
        mf = json.loads(mf_path.read_text(encoding="utf-8"))
        isym = mf["fields"].index("symbol")
        funds = {str(r[isym]).strip().upper() for r in mf["data"] if r[isym]}
        denied = sec_deny_list(cache, funds, excl_sic, {t.upper() for t in u.get("etn_deny_list", [])})
        eligible = None
        n_filter = len(denied)
        sec_inputs["fund_list"] = {"path": u["sec_fund_list"], "sha256": _sha256(mf_path), "symbols": len(funds),
                                   "retrieved_utc": u.get("sec_fund_list_retrieved_utc")}
        sec_inputs["etn_deny_list"] = sorted(u.get("etn_deny_list", []))
    else:
        raise SystemExit(f"unknown universe.equity_filter {mode!r}")
    members, excluded = universe_membership(ranked, int(u["top_n"]), eligible, denied)
    # the type check must have covered every ticker ranked at or above each year's cut-off
    for (y,), g in members.group_by(["year"]):
        cut = g["med_dv"].min()
        above = ranked.filter((pl.col("year") == y) & (pl.col("med_dv") >= cut) & pl.col("quality_reason").is_null())
        unchecked = [t for t in above["ticker"].to_list() if t not in cache]
        if unchecked:
            raise SystemExit(f"year {y}: {len(unchecked)} tickers above the cut-off lack an entity check; raise k")
    uni_ids = sorted(members["security_id"].unique().to_list())
    uni_tickers = sorted({s.split("#")[0] for s in uni_ids})
    del daily
    event(LOG, "universe_done", issues=len(uni_ids), seconds=round(time.monotonic() - t0, 1))

    # 2. canonical bars for universe issues (all their history from bars_start)
    full = (parse_prices(prices).filter((pl.col("session_date") >= start) & pl.col("ticker").is_in(uni_tickers))
            .collect(engine="streaming"))
    full = assign_segments(full, gap).filter(pl.col("security_id").is_in(uni_ids))
    bars = canonical_bars(full, seams, snap)
    del full
    master = security_master(bars)
    membership = members.select("security_id", "start_date", "end_date", "year", "rank", "med_dv")
    excl_summary = (excluded.group_by("year", "reason").len().sort("year", "reason"))

    # 3. news + coverage
    manifest = json.loads((ROOT / "manifests" / "fnspid" / f"{snap}.json").read_text(encoding="utf-8"))
    nf = next(f for f in manifest["files"] if f["path"].endswith("nasdaq_exteral_data.csv"))
    ingested = datetime.fromisoformat(nf["verified_utc"]).astimezone(timezone.utc)
    news = canonical_news(pl.scan_parquet(str(ROOT / cfg["staged"]["news"] / "*.parquet")), master, cfg["news"],
                          ingested, snap)
    coverage = coverage_intervals(uni_ids, cfg["news"]["coverage"], "fnspid_nasdaq_exteral_data")

    # 4. contract check (raises on violation)
    Phase3Inputs.checked(bars, master, news, coverage)

    outputs = {"bars": _write(bars, out["bars"]), "security_master": _write(master, out["security_master"]),
               "membership": _write(membership, out["membership"]), "news": _write(news, out["news"]),
               "coverage": _write(coverage, out["coverage"])}
    by_year = members.group_by("year").agg(issues=pl.len(), min_med_dv=pl.col("med_dv").min(),
                                           median_med_dv=pl.col("med_dv").median()).sort("year")
    rep = ROOT / out["report_dir"]
    rep.mkdir(parents=True, exist_ok=True)
    by_year.write_csv(rep / "universe_by_year.csv")
    excluded.write_csv(rep / "universe_exclusions_above_cutoff.csv")
    excl_summary.write_csv(rep / "universe_exclusions_summary.csv")
    summary = {
        "generated_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "staged_price_rows": total_rows,
        "price_rows_from_bars_start": rows_from_start,
        "price_rows_before_bars_start_excluded": total_rows - rows_from_start,
        "tickers_from_bars_start": n_tickers, "issue_segments_from_bars_start": n_segments,
        "segments_created_by_gap_rule": n_segments - n_tickers,
        "universe_issues_union": len(uni_ids), "universe_tickers_union": len(uni_tickers),
        "universe_exclusions_above_cutoff": {f"{r['year']}:{r['reason']}": r["len"] for r in excl_summary.to_dicts()},
        "universe_id": u["id"], "equity_filter": mode,
        "sec_entity_cache": {"path": u["sec_entity_cache"], "entries": len(cache),
                             ("eligible_operating" if denied is None else "denied_tickers"): n_filter},
        "bars_rows": bars.height,
        "bars_flags": {
            "adjustment_unverified": int((~bars["adjustment_verified"]).sum()),
            "basis_break_before": int(bars["basis_break_before"].sum()),
            "dividend_ex": int(bars["dividend_ex"].sum()),
            "unexplained_split_like_jump": int(bars["unexplained_split_like_jump"].sum()),
            "source_timestamp_null": bars.height,
        },
        "bars_date_range": [str(bars["session_date"].min()), str(bars["session_date"].max())],
        "news_rows": news.height,
        "news_by_class": {r["timestamp_class"]: r["len"] for r in news.group_by("timestamp_class").len().to_dicts()},
        "news_unmapped_security": int(news["security_id"].null_count()),
        "news_date_range": [str(news["source_date"].min()), str(news["source_date"].max())],
        "coverage_rows": coverage.height,
        "contract_check": "PASS (Phase3Inputs.checked)",
        "seconds": round(time.monotonic() - t0, 1),
    }
    (rep / "validation_summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    content = {"config": {"path": cfg_path, "sha256": cfg_l.sha256}, "code_version": code_version(),
               "source_snapshot_id": snap, "source_files": manifest["files"], "outputs": outputs}
    if denied is not None:                                       # v1 manifests keep their original shape
        content["sec_inputs"] = sec_inputs
    sha = hashlib.sha256(json.dumps(content, sort_keys=True, default=str).encode()).hexdigest()
    (rep / "phase2_manifest.json").write_text(json.dumps({"content": content, "content_sha256": sha,
                                                          "run": {"built_utc": summary["generated_utc"]}},
                                                         indent=2, default=str) + "\n", encoding="utf-8")
    print(json.dumps({"content_sha256": sha, **{k: v for k, v in summary.items() if k not in ("generated_utc",)}},
                     indent=1, default=str))
    return 0


if __name__ == "__main__":
    sys.exit(main())
