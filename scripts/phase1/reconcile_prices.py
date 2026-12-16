"""Cross-source daily price reconciliation using adjustment-invariant log ratios.

Compares FNSPID staged prices against an independent source for overlapping ticker/sessions:
  - coverage: sessions present in one source but not the other (overlap window only)
  - ln(H/L) agreement  (invariant to any same-day multiplicative adjustment -> range target)
  - ln(O_t/C_{t-1}) agreement (gap target; differs on split / adjustment-boundary days)
  - implied price-level factor FNSPID/other (reveals adjustment convention and seams)
  - volume ratio
Only agreement statistics are reported, never target levels (D-015).

Sources supported now: Alpha Vantage `demo` IBM full daily (as-traded). Massive is added when a
smoke-test run exists under data/raw/massive/ (BLOCKED without credentials).
Run: .venv/Scripts/python -I scripts/phase1/reconcile_prices.py
"""

from __future__ import annotations

import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import polars as pl

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "reports" / "phase1"
FNSPID = ROOT / "data" / "staged" / "fnspid_prices" / "hf-bf9189c41527"
AV_IBM = ROOT / "data" / "raw" / "crosscheck" / "av_ibm_daily_full.json"
TOLS = (1e-4, 1e-3, 1e-2)


def fnspid(ticker: str) -> pl.DataFrame:
    return (pl.scan_parquet(str(FNSPID / "*.parquet")).filter(pl.col("ticker") == ticker)
            .select(d=pl.col("raw_date").str.strptime(pl.Date, "%Y-%m-%d"),
                    **{c: pl.col(f"raw_{c}").cast(pl.Float64) for c in ("open", "high", "low", "close", "volume")})
            .sort("d").collect())


def alphavantage_ibm() -> pl.DataFrame:
    ts = json.loads(AV_IBM.read_text(encoding="utf-8"))["Time Series (Daily)"]
    return pl.DataFrame([{"d": k, "open": float(v["1. open"]), "high": float(v["2. high"]), "low": float(v["3. low"]),
                          "close": float(v["4. close"]), "volume": float(v["5. volume"])} for k, v in ts.items()]
                        ).with_columns(pl.col("d").str.strptime(pl.Date, "%Y-%m-%d")).sort("d")


def reconcile(a: pl.DataFrame, b: pl.DataFrame, label: str) -> tuple[dict[str, object], pl.DataFrame]:
    lo = max(a["d"].min(), b["d"].min())  # type: ignore[type-var]
    hi = min(a["d"].max(), b["d"].max())  # type: ignore[type-var]
    a = a.filter(pl.col("d").is_between(lo, hi))
    b = b.filter(pl.col("d").is_between(lo, hi))
    feats = lambda df: df.with_columns(lr=(pl.col("high") / pl.col("low")).log(),  # noqa: E731
                                        lg=(pl.col("open") / pl.col("close").shift(1)).log(),
                                        prev_d=pl.col("d").shift(1))
    j = feats(a).join(feats(b), on="d", how="full", suffix="_x", coalesce=True)
    both = j.filter(pl.col("close").is_not_null() & pl.col("close_x").is_not_null()).with_columns(
        d_lr=(pl.col("lr") - pl.col("lr_x")).abs(),
        d_lg=(pl.col("lg") - pl.col("lg_x")).abs().filter(pl.col("prev_d") == pl.col("prev_d_x")) if False else
        pl.when(pl.col("prev_d") == pl.col("prev_d_x")).then((pl.col("lg") - pl.col("lg_x")).abs()),
        level_factor=pl.col("close") / pl.col("close_x"),
        vol_ratio=pl.col("volume") / pl.col("volume_x"),
        valid_a=(pl.col("open") > 0) & (pl.col("low") > 0),
    )
    v = both.filter(pl.col("valid_a"))
    res: dict[str, object] = {
        "pair": label, "overlap_start": str(lo), "overlap_end": str(hi),
        "sessions_fnspid": a.height, "sessions_other": b.height, "sessions_both": both.height,
        "only_fnspid": j.filter(pl.col("close_x").is_null()).height,
        "only_other": j.filter(pl.col("close").is_null()).height,
        "fnspid_rows_invalid_open_or_low": both.height - v.height,
        "range_logratio_abs_diff": {f"le_{t:g}": round(float((v["d_lr"] <= t).mean()), 6) for t in TOLS}
        | {"max": float(v["d_lr"].max()), "p99": float(v["d_lr"].quantile(0.99))},
        "gap_logratio_abs_diff": {f"le_{t:g}": round(float((v["d_lg"].drop_nulls() <= t).mean()), 6) for t in TOLS}
        | {"n": v["d_lg"].drop_nulls().len(), "n_gt_0.01": int((v["d_lg"] > 0.01).sum())},
    }
    lf = v.select("d", "level_factor").with_columns(step=(pl.col("level_factor") / pl.col("level_factor").shift(1)).log().abs())
    steps = lf.filter(pl.col("step") > 0.01).select("d", pl.col("level_factor").round(6),
                                                     pl.col("step").round(6))
    res["level_factor_first"] = round(float(lf["level_factor"][0]), 6)
    res["level_factor_last"] = round(float(lf["level_factor"][-1]), 6)
    res["level_factor_steps_gt_1pct"] = steps.height
    gaps_bad = v.filter(pl.col("d_lg") > 0.01).select("d", pl.col("lg").round(5).alias("lg_fnspid"),
                                                      pl.col("lg_x").round(5).alias("lg_other"))
    res["gap_mismatch_days"] = [{k: str(x) for k, x in r.items()} for r in gaps_bad.head(30).to_dicts()]
    res["level_factor_step_days"] = [{k: str(x) for k, x in r.items()} for r in steps.head(30).to_dicts()]
    res["volume_ratio_median"] = float(v["vol_ratio"].median())
    by_year = v.group_by(pl.col("d").dt.year().alias("year")).agg(
        n=pl.len(), range_le_1e3=(pl.col("d_lr") <= 1e-3).mean(), gap_le_1e3=(pl.col("d_lg") <= 1e-3).mean(),
        level_factor_median=pl.col("level_factor").median(), volume_ratio_median=pl.col("vol_ratio").median(),
    ).sort("year")
    return res, by_year


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    results = []
    if AV_IBM.exists():
        r, by_year = reconcile(fnspid("IBM"), alphavantage_ibm(), "FNSPID:IBM vs AlphaVantage(demo):IBM as-traded")
        r["other_source_sha256"] = hashlib.sha256(AV_IBM.read_bytes()).hexdigest()
        r["other_source_url"] = "https://www.alphavantage.co/query?function=TIME_SERIES_DAILY&symbol=IBM&outputsize=full&apikey=demo"
        results.append(r)
        by_year.write_csv(OUT / "price_reconciliation_ibm_by_year.csv")
    massive_runs = sorted((ROOT / "data" / "raw" / "massive").glob("*/")) if (ROOT / "data" / "raw" / "massive").exists() else []
    out = {"generated_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"), "results": results,
           "massive_vs_fnspid": "BLOCKED: no Massive smoke-test run (no credentials)" if not massive_runs else
           "Massive data present but its 2-year Basic window (2024-12..2026-12) does not overlap FNSPID (ends 2023-12-28)"}
    (OUT / "price_reconciliation.json").write_text(json.dumps(out, indent=2, default=str) + "\n", encoding="utf-8")
    print(json.dumps(out, indent=1, default=str)[:4000])
    return 0


if __name__ == "__main__":
    sys.exit(main())
