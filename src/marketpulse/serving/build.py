"""Build the dashboard serving store (D-048: nothing dated after `visible_until` is written).

Pure core `build_store(...)` over input frames and run directories, so tests can drive it with the
synthetic fixture. The real-data entry point is scripts/phase8/build_serving_store.py.
"""

from __future__ import annotations

import hashlib
import json
import shutil
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any

import polars as pl

from marketpulse.lineage.manifest import code_version, logical_hash

TASK_COLS = {"RANGE_CONT": "yhat", "GAP_CONT": "yhat", "RANGE_EVENT": "p", "GAP_EVENT": "p"}
OUTCOME_COLS = ["y_range_log", "y_gap_abs_log", "y_gap_signed_log", "y_range_event", "y_gap_event"]
META_COLS = ["sample_id", "security_id", "ticker", "ticker_mapping_status", "forecast_origin_session", "forecast_cutoff_at",
             "target_session", "target_is_early_close", "origin_bar_availability", "origin_bar_valid", "origin_bar_reason",
             "range_label_reason", "gap_label_reason", "range_thr", "gap_thr", "range_thr_window_start",
             "range_thr_window_end", "gap_thr_window_start", "gap_thr_window_end", "threshold_policy", "threshold_method",
             "threshold_k", "threshold_lookback", "partition"]
BAR_COLS = ["security_id", "ticker", "session_date", "open_split", "high_split", "low_split", "close_split", "volume",
            "adjustment_verified", "basis_break_before", "dividend_ex"]
METRIC_FILES = ["baseline_metrics_continuous.csv", "baseline_metrics_events.csv", "baseline_head_to_head_continuous.csv",
                "baseline_head_to_head_events.csv", "coverage_and_exclusions.csv", "diagnostics/reliability_tables.csv"]


def _write(df: pl.DataFrame, path: Path, sort: list[str]) -> dict[str, Any]:
    path.parent.mkdir(parents=True, exist_ok=True)
    df = df.sort(sort)
    df.write_parquet(path, row_group_size=50_000)
    return {"rows": df.height, "logical_sha256": logical_hash(df)}


def build_store(*, phase3_dir: Path, phase4_dir: Path, bars: pl.DataFrame, security_master: pl.DataFrame,
                membership: pl.DataFrame, news: pl.DataFrame, cfg: dict[str, Any], out_root: Path,
                visible_until: date, evidence_status: str, universe_version: str) -> dict[str, Any]:
    v = pl.lit(visible_until)
    p4 = json.loads((phase4_dir / "run_manifest.json").read_text(encoding="utf-8"))
    p3 = json.loads((phase3_dir / "lineage.json").read_text(encoding="utf-8"))
    store_id = f"{universe_version}-p4-{p4['content_sha256'][:10]}-vis-{visible_until.isoformat()}"
    out = out_root / store_id
    if out.exists():
        shutil.rmtree(out)
    tables: dict[str, Any] = {}

    # forecasts: chosen models only, origins <= visible_until
    parts = []
    for task, col in TASK_COLS.items():
        m = cfg["models"][task]
        models = [m["primary"], *m.get("context", [])]
        parts.append(pl.scan_parquet(phase4_dir / "predictions" / f"{task}.parquet")
                     .filter(pl.col("model").is_in(models) & (pl.col("forecast_origin_session") <= v))
                     .select("sample_id", "security_id", pl.col("forecast_origin_session").alias("origin"),
                             pl.col("target_session").alias("target"), pl.lit(task).alias("task"), "model",
                             pl.col(col).cast(pl.Float64).alias("value"), "reason")
                     .collect())
    fc = pl.concat(parts)
    tables["forecasts"] = _write(fc, out / "forecasts.parquet", ["security_id", "origin", "task", "model"])

    labels = pl.scan_parquet(phase3_dir / "labels" / "samples_labels.parquet")
    keep = [c for c in META_COLS if c in labels.collect_schema().names()]
    meta = labels.filter(pl.col("forecast_origin_session") <= v).select(keep).collect()
    tables["samples_meta"] = _write(meta, out / "samples_meta.parquet", ["security_id", "forecast_origin_session"])
    outc = (labels.filter(pl.col("target_session") <= v)
            .select("sample_id", "security_id", "forecast_origin_session", "target_session",
                    *[pl.col(c).cast(pl.Float64) for c in OUTCOME_COLS]).collect())
    tables["outcomes"] = _write(outc, out / "outcomes.parquet", ["security_id", "target_session"])

    bcols = [c for c in BAR_COLS if c in bars.columns]
    tables["bars"] = _write(bars.filter(pl.col("session_date") <= v).select(bcols), out / "bars.parquet",
                            ["security_id", "session_date"])

    assigned = pl.read_parquet(phase3_dir / "news" / "articles_assigned.parquet").select(
        "article_id", "effective_class", "eligibility_status", "eligible_origin_session", "dup_group_id")
    nw = (news.select("article_id", "security_id", "title", "publisher", "url", "source_date", "timestamp_class")
          .join(assigned, on="article_id", how="left")
          .filter(pl.col("security_id").is_not_null() & pl.col("source_date").is_not_null() & (pl.col("source_date") <= v)))
    tables["news"] = _write(nw, out / "news.parquet", ["security_id", "source_date", "article_id"])

    mem = membership.filter(pl.col("start_date") <= v).with_columns(
        end_date=pl.when(pl.col("end_date") > v).then(v).otherwise(pl.col("end_date")))
    sec = mem.join(security_master.select("security_id", "ticker"), on="security_id", how="left")
    tables["securities"] = _write(sec, out / "securities.parquet", ["security_id", "start_date"])

    (out / "metrics").mkdir(parents=True, exist_ok=True)
    for f in METRIC_FILES:
        src = phase4_dir / f
        if src.exists():
            dst = out / "metrics" / Path(f).name
            shutil.copyfile(src, dst)
            tables[f"metrics/{Path(f).name}"] = {"sha256": hashlib.sha256(dst.read_bytes()).hexdigest()}

    manifest = {
        "store_id": store_id, "mode": cfg.get("mode", "historical_replay"), "visible_until": visible_until.isoformat(),
        "universe_version": universe_version, "evidence_status": evidence_status,
        "models": cfg["models"], "caveats": cfg.get("caveats", []),
        "inputs": {"phase3_lineage_sha256": p3["content_sha256"], "phase3_dataset_version": p3["content"]["dataset_version"],
                   "phase4_run_sha256": p4["content_sha256"], "phase4_source_revision": p4["content"].get("source_revision"),
                   "baseline_config_sha256": p4["content"].get("baseline_config_sha256")},
        "tables": tables, "code_version": code_version(),
        "built_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }
    (out / "manifest.json").write_text(json.dumps(manifest, indent=2, default=str) + "\n", encoding="utf-8")
    return manifest
