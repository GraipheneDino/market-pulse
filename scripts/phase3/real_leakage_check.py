"""Phase 3 leakage audit on REAL Phase 2 inputs (subset of issues).

For each origin T, builds the pipeline three ways on the same 12 issues:
  full       all Phase 2 inputs
  truncated  bars with session_date <= T (+ an unusable stub row so T's next session exists);
             news available by cutoff(T) only (date-only: source_date < T)
  poisoned   bars after T multiplied by 9; extra date-only articles dated T and later
Market features (sessions <= T) and news features (origins <= T) must be identical across all three.
Only FEATURES are compared; no label statistics are computed.

Run: .venv/Scripts/python -I scripts/phase3/real_leakage_check.py [--curated DIR] [--report-dir DIR]
                                                                [--build-config C]
Defaults (universe v1): --curated data/curated --report-dir reports/phase3.
Universe v2: --curated data/curated_v2 --report-dir reports/phase3_v2 --build-config configs/dataset_build/v2.yaml
Writes <report-dir>/real_leakage_check.json
"""

from __future__ import annotations

import argparse
import json
import sys
import tempfile
from datetime import date, datetime, timezone
from pathlib import Path

import polars as pl

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts" / "phase3"))

from marketpulse.datasets.contracts import Phase3Inputs  # noqa: E402
from marketpulse.datasets.pipeline import build_all  # noqa: E402

ORIGINS = [date(2014, 6, 16), date(2019, 3, 14), date(2021, 11, 4)]
N_ISSUES = 12


def _load(curated: str) -> tuple[pl.DataFrame, ...]:
    def rd(p: str) -> pl.DataFrame:
        return pl.read_parquet(str(ROOT / curated / p / "*.parquet"))
    return (rd("market/bars_daily"), rd("reference/security_ticker_history"),
            rd("news/articles"), rd("news/coverage_intervals"),
            rd("reference/universe_membership").select("security_id", "start_date", "end_date"))


def _feats(out: Path, origin: date) -> dict[str, pl.DataFrame]:
    lab = pl.read_parquet(out / "labels" / "samples_labels.parquet").select("sample_id", "forecast_origin_session")
    res = {}
    for p in sorted((out / "features").glob("news_*.parquet")):
        f = pl.read_parquet(p).join(lab, on="sample_id")
        res[p.stem] = f.filter(pl.col("forecast_origin_session") <= origin).drop("forecast_origin_session").sort("sample_id")
    m = pl.read_parquet(out / "features" / "market.parquet")
    res["market"] = m.filter(pl.col("session_date") <= origin).sort("security_id", "session_date")
    return res


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--curated", default="data/curated")
    ap.add_argument("--report-dir", default="reports/phase3")
    ap.add_argument("--build-config", default="configs/dataset_build/v1.yaml")
    args = ap.parse_args(argv)
    bars, master, news, cov, mem = _load(args.curated)
    ids = sorted(mem["security_id"].unique().to_list())
    subset = ids[:: max(1, len(ids) // N_ISSUES)][:N_ISSUES]
    f = lambda df: df.filter(pl.col("security_id").is_in(subset))  # noqa: E731
    bars, master, news, cov, mem = f(bars), f(master), f(news), f(cov), f(mem)
    results = []
    with tempfile.TemporaryDirectory() as tmp:
        t = Path(tmp)
        build_all(Phase3Inputs.checked(bars, master, news, cov, mem), t / "full", "leak", "phase2-subset", args.build_config)
        for origin in ORIGINS:
            stub = (bars.filter(pl.col("session_date") > origin).sort("session_date").group_by("security_id").first()
                    .select(bars.columns).with_columns(adjustment_verified=pl.lit(False)))
            tb = pl.concat([bars.filter(pl.col("session_date") <= origin), stub])
            tn = news.filter(pl.col("source_date").is_null() | (pl.col("source_date") < origin)
                             | (pl.col("timestamp_class") == "unverified_research_only"))
            build_all(Phase3Inputs.checked(tb, master, tn, cov, mem), t / f"trunc_{origin}", "leak", "phase2-subset",
                      args.build_config)
            num = [c for c, d in bars.schema.items() if d == pl.Float64]
            pb = bars.with_columns([pl.when(pl.col("session_date") > origin).then(pl.col(c) * 9).otherwise(pl.col(c)).alias(c)
                                    for c in num])
            fut = (news.filter(pl.col("timestamp_class") == "date_only_lagged").head(200)
                   .with_columns(article_id=pl.concat_str([pl.lit("FUT-"), pl.col("article_id")]),
                                 source_date=pl.lit(origin), url=pl.concat_str([pl.lit("future/"), pl.col("article_id")])))
            build_all(Phase3Inputs.checked(pb, master, pl.concat([news, fut]), cov, mem), t / f"pois_{origin}", "leak",
                      "phase2-subset", args.build_config)
            a = _feats(t / "full", origin)
            for variant in ("trunc", "pois"):
                b = _feats(t / f"{variant}_{origin}", origin)
                for k in a:
                    same = a[k].equals(b[k])
                    results.append({"origin": str(origin), "variant": variant, "table": k, "rows": a[k].height,
                                    "identical": bool(same)})
    out = {"generated_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"), "curated": args.curated,
           "build_config": args.build_config, "issues": subset,
           "origins": [str(o) for o in ORIGINS], "results": results,
           "all_identical": all(r["identical"] for r in results),
           "compared": "features only (market and news); labels never compared or summarised"}
    rep = ROOT / args.report_dir
    rep.mkdir(parents=True, exist_ok=True)
    (rep / "real_leakage_check.json").write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"all_identical": out["all_identical"], "checks": len(results),
                      "failures": [r for r in results if not r["identical"]]}, indent=1))
    return 0 if out["all_identical"] else 4


if __name__ == "__main__":
    sys.exit(main())
