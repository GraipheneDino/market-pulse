"""Build the standalone MarketPulse results dashboard (one offline HTML file).

    .venv/Scripts/python scripts/report/build_results_dashboard.py [--out reports/dashboard/marketpulse_results.html]

It reads only committed outputs under reports/ (and the frozen Phase 5 predictions for the
partition row counts), records the SHA-256 of every file it read, and embeds the data in
scripts/report/results_dashboard_template.html. The page makes no network requests.

It refuses to run unless the joint test unlock is logged (D-052), because the page shows
test-window results. Nothing is recomputed from test labels: every number is copied from
a file that the pre-registered evaluation already wrote.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
TEMPLATE = ROOT / "scripts" / "report" / "results_dashboard_template.html"
DEFAULT_OUT = ROOT / "reports" / "dashboard" / "marketpulse_results.html"
UNLOCK_LOG = ROOT / "reports" / "phase5" / "test_access_log.jsonl"
TASKS = ["RANGE_CONT", "GAP_CONT", "RANGE_EVENT", "GAP_EVENT"]

SOURCES: dict[str, str] = {}


def _rel(p: Path) -> str:
    return p.relative_to(ROOT).as_posix()


def _track(p: Path) -> Path:
    SOURCES[_rel(p)] = hashlib.sha256(p.read_bytes()).hexdigest()
    return p


def _num(v: str) -> Any:
    if v == "":
        return None
    if v in ("true", "false"):
        return v == "true"
    try:
        f = float(v)
    except ValueError:
        return v
    return int(f) if f.is_integer() and "." not in v and "e" not in v.lower() else f


def rows(rel: str, keep: list[str] | None = None, where: dict[str, Any] | None = None) -> list[dict[str, Any]]:
    p = _track(ROOT / rel)
    with p.open(encoding="utf-8", newline="") as fh:
        out = []
        for r in csv.DictReader(fh):
            if where and any(r.get(k) not in (v if isinstance(v, (list, tuple, set)) else [v]) for k, v in where.items()):
                continue
            d = {k: _num(v) for k, v in r.items() if keep is None or k in keep}
            out.append(d)
    return out


def js(rel: str) -> Any:
    return json.loads(_track(ROOT / rel).read_text(encoding="utf-8"))


def git(*args: str) -> str:
    try:
        return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return ""


def partition_counts() -> list[dict[str, Any]]:
    import polars as pl
    p = ROOT / "data" / "processed" / "phase5_v2" / "predictions" / "RANGE_CONT.parquet"
    if not p.is_file():
        return []
    df = pl.read_parquet(p, columns=["security_id", "target_session", "partition", "model"]).filter(pl.col("model") == "M2_F2")
    g = (df.group_by("partition").agg(pl.len().alias("rows"), pl.col("security_id").n_unique().alias("issues"),
                                      pl.col("target_session").min().cast(pl.Utf8).alias("first"),
                                      pl.col("target_session").max().cast(pl.Utf8).alias("last"))
         .sort("first"))
    SOURCES[_rel(p) + " (M2_F2 rows; partition counts only)"] = "gitignored data; hash in reports/phase5/freeze.json"
    return g.to_dicts()


def build() -> dict[str, Any]:
    entries = [json.loads(x) for x in UNLOCK_LOG.read_text(encoding="utf-8").splitlines() if x.strip()] \
        if UNLOCK_LOG.is_file() else []
    if not entries:
        raise SystemExit("BLOCKED: no logged joint test unlock (D-052); the dashboard shows test results only after it.")
    _track(UNLOCK_LOG)
    T5, T6, T7 = "reports/phase5/test/", "reports/phase6/test/", "reports/phase7/test/"
    f5, f6, f7 = js("reports/phase5/freeze.json"), js("reports/phase6/freeze.json"), js("reports/phase7/freeze.json")
    r6, r7 = js(T6 + "test_results.json"), js(T7 + "test_results.json")
    m5, m6, m7 = js(T5 + "evaluate_manifest.json"), js(T6 + "evaluate_manifest.json"), js(T7 + "evaluate_manifest.json")
    js(T5 + "corrections/q90_correction_manifest.json")

    cmp_cols = ["task", "model", "reference", "comparison", "p_id", "rows", "dates", "loss_model", "loss_reference",
                "rel_improvement", "rel_ci95_lo", "rel_ci95_hi", "dm_p_two_sided", "p_holm", "verdict", "tost_p_tost",
                "tost_margin_rel", "equivalence_attainable", "coverage_model", "coverage_reference", "mean_width_q90_minus_q50"]
    imp = rows("reports/phase5/permutation_importance.csv", ["task", "feature", "increase", "base_loss"])
    imp_top = []
    for t in TASKS:
        imp_top += sorted([r for r in imp if r["task"] == t], key=lambda r: -r["increase"])[:12]
    sel = rows("reports/phase5/selection_summary.csv")
    sel_best: dict[tuple[str, str, str], dict[str, Any]] = {}
    for r in sel:
        k = (r["task"], r["model"], r["feature_set"])
        if k not in sel_best or r["score"] < sel_best[k]["score"]:
            sel_best[k] = r
    return {
        "meta": {
            "generated_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "head": git("rev-parse", "--short", "HEAD"), "branch": git("rev-parse", "--abbrev-ref", "HEAD"),
            "unlock": entries[0], "unlock_phases": [e.get("phase") for e in entries],
            "evaluations": {"5": m5.get("source_revision"), "6": m6.get("source_revision"), "7": m7.get("source_revision")},
            "code_version": m5.get("code_version"),
            "freeze_utc": {"5": f5.get("frozen_utc"), "6": f6.get("frozen_utc"), "7": f7.get("frozen_utc")},
            "regime_cutpoints": f5.get("regime_cutpoints"),
            "evidence": m5.get("evidence_status"),
        },
        "partitions": partition_counts(),
        "p4": {
            "cont": rows("reports/phase4_v2/baseline_metrics_continuous.csv", ["task", "partition", "model", "mae_pooled", "forecasts"]),
            "events": rows("reports/phase4_v2/baseline_metrics_events.csv",
                           ["task", "partition", "model", "brier", "roc_auc", "pr_auc", "prevalence", "forecasts"]),
        },
        "p5": {
            "primary": rows(T5 + "primary_comparisons.csv", cmp_cols),
            "secondary": rows(T5 + "secondary_comparisons.csv", cmp_cols),
            "q90": rows(T5 + "corrections/q90_corrected.csv", cmp_cols),
            "metrics": rows(T5 + "test_metrics.csv", ["task", "model", "forecasts", "mae", "rmse", "pinball_q50", "pinball_q90",
                                                      "coverage_q90", "brier", "log_loss", "pr_auc", "roc_auc", "prevalence"]),
            "slices": rows(T5 + "slices.csv"),
            "validation": [{"task": t, "selected": f5["tasks"][t]["selected"], "reference": f5["tasks"][t]["primary_reference"],
                            "rel_improvement": f5["tasks"][t]["validation_primary_comparison"]["rel_improvement"],
                            "half_width": f5["tasks"][t]["precision_rule"]["validation_ci95_half_width_rel"],
                            "attainable": f5["tasks"][t]["precision_rule"]["equivalence_attainable"]} for t in TASKS],
            "selection": sorted(sel_best.values(), key=lambda r: (r["task"], r["score"])),
            "importance": imp_top,
        },
        "p6": {
            "primary": rows(T6 + "primary_P1_P4.csv", cmp_cols),
            "secondary": rows(T6 + "secondary.csv", cmp_cols),
            "slices": rows(T6 + "slices.csv"),
            "metrics": rows(T6 + "test_metrics.csv", ["task", "model", "mae", "pinball_q50", "brier", "log_loss", "pr_auc", "roc_auc"]),
            "h3": r6.get("H3"),
            "validation": [{"task": t, "C": f6["tasks"][t]["C_market_news"]["rel_improvement_vs_A"],
                            "B": f6["tasks"][t]["B_news_calendar"]["rel_improvement_vs_A"],
                            "half_width": f6["tasks"][t]["precision_rule"]["validation_ci95_half_width_rel"]} for t in TASKS],
        },
        "p7": {
            "primary": rows(T7 + "primary_H4_H5.csv", ["family", "id", "comparison", "statistic", "task", "diff", "estimate",
                                                       "boot_ci95_lo", "boot_ci95_hi", "rel_improvement", "rel_ci95_lo", "rel_ci95_hi",
                                                       "mean_daily_diff_ref_minus_model", "p_family", "p_boot",
                                                       "p_holm", "verdict", "coverage_static", "coverage_aci", "high_slope",
                                                       "other_slope", "high_intercept", "other_intercept"]),
            "calibration": rows(T7 + "calibration_metrics.csv", where={"model": "phase5_primary"}),
            "reliability": rows(T7 + "reliability.csv", where={"model": "phase5_primary"}),
            "cal_drift": rows(T7 + "calibration_drift.csv"),
            "intervals": rows(T7 + "interval_metrics.csv"),
            "slices_int": rows(T7 + "slices_intervals.csv"),
            "slices_ev": rows(T7 + "slices_events.csv", where={"model": "phase5_primary"}),
            "aci": r7.get("aci"), "cusum": r7.get("cusum"), "pinball_dm": r7.get("pinball_dm"), "caveat": r7.get("caveat"),
            "conformal": {t: f7["conformal"][t].get("offset") for t in ("RANGE_CONT", "GAP_CONT")},
            "error_drift": rows(T7 + "error_drift.csv", where={"partition": ["validation", "calibration", "test"]}),
            "target_drift": rows(T7 + "target_drift.csv", ["month", "rows", "mean", "partition", "task"]),
            "feature_top": rows(T7 + "feature_drift_top.csv"),
            "news": rows(T7 + "news_coverage_drift.csv"),
        },
        "sources": SOURCES,
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", type=Path, default=DEFAULT_OUT)
    a = ap.parse_args(argv)
    data = build()
    payload = json.dumps(data, separators=(",", ":"), default=str).replace("</", "<\\/")
    html = TEMPLATE.read_text(encoding="utf-8").replace("/*__MARKETPULSE_DATA__*/null", payload)
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(html, encoding="utf-8")
    print(json.dumps({"status": "DONE", "out": str(a.out), "bytes": len(html.encode()), "sources": len(SOURCES)}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
