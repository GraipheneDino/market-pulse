"""Phase 3 build orchestration: samples -> labels -> events -> market features -> news views -> splits.

Outputs under <out_dir>/:
  labels/samples_labels.parquet, labels/events_<policy>.parquet (sensitivity variants)
  features/market.parquet, features/news_<variant>.parquet, news/articles_assigned.parquet (no text)
  datasets/<family>/<view>[/<variant>].parquet
  reports/*.csv|json  (exclusions, label summary OUTSIDE the test partition, missingness, news classes, splits)
  lineage.json        {"content": deterministic, "content_sha256": ..., "run": timestamps}
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

import polars as pl

from marketpulse.core.calendar import session_table
from marketpulse.core.config import LoadedConfig, load_config
from marketpulse.core.logging import event, get_logger
from marketpulse.datasets.contracts import Phase3Inputs
from marketpulse.datasets.samples import build_samples
from marketpulse.datasets.splits import assign_partition, split_manifest
from marketpulse.datasets.views import FAMILIES, build_views
from marketpulse.features.market import attach_market_features, feature_columns, market_features
from marketpulse.labels.targets import attach_labels, prepare_bars
from marketpulse.labels.thresholds import attach_events, policies_from_config
from marketpulse.lineage.manifest import code_version, logical_hash
from marketpulse.news.availability import PREDICTIVE, assign_availability
from marketpulse.news.features import news_features

LOG = get_logger("marketpulse.phase3")
BUILD_CFG = "configs/dataset_build/v1.yaml"


@dataclass
class BuildResult:
    out_dir: Path
    manifest: dict[str, Any]
    views: dict[str, pl.DataFrame]


def _configs(build_cfg: str = BUILD_CFG) -> dict[str, LoadedConfig]:
    b = load_config(build_cfg)
    return {"build": b, "targets": load_config(b.data["target_contract"]),
            "market": load_config(b.data["market_features"]), "news": load_config(b.data["news_availability"]),
            "split": load_config(b.data["split"])}


def _write(df: pl.DataFrame, path: Path) -> str:
    path.parent.mkdir(parents=True, exist_ok=True)
    df.write_parquet(path)
    return logical_hash(df)


def build_all(inputs: Phase3Inputs, out_dir: Path, dataset_version: str, input_label: str,
              build_cfg: str = BUILD_CFG) -> BuildResult:
    """`build_cfg` selects the dataset-build config (v1: universe v1 inputs; v2: universe v2 inputs, D-014v2)."""
    cfg = _configs(build_cfg)
    tc = cfg["targets"].data
    tdv = f"{tc['id']}-v{tc['version']}"
    lo = min(inputs.bars["session_date"].min(), inputs.news["source_date"].min() or inputs.bars["session_date"].min())  # type: ignore[type-var]
    hi = inputs.bars["session_date"].max()
    sessions = session_table(lo - timedelta(days=60), hi + timedelta(days=10))  # type: ignore[operator]
    event(LOG, "build_start", dataset_version=dataset_version, input=input_label, bars=inputs.bars.height,
          news=inputs.news.height)

    prepared, dups = prepare_bars(inputs.bars, sessions, float(tc["price_basis"]["ohlc_relative_tolerance"]))
    samples = build_samples(prepared, sessions, inputs.security_master, tdv, dataset_version, inputs.membership)
    labelled = attach_labels(samples, prepared)
    policies = policies_from_config(tc)
    primary = attach_events(labelled, prepared, policies[0])
    feats = market_features(prepared, cfg["market"].data)
    mcols = feature_columns(feats)
    base = assign_partition(attach_market_features(primary, feats), cfg["split"].data)

    assigned = assign_availability(inputs.news, sessions)
    windows = [int(w) for w in cfg["news"].data["aggregation"]["windows_sessions"]]
    news = {v: news_features(base, assigned, inputs.coverage, sessions, v, windows) for v in PREDICTIVE}
    views, excl, common = build_views(base, mcols, news)

    hashes: dict[str, str] = {}
    hashes["labels/samples_labels"] = _write(base.drop(mcols), out_dir / "labels" / "samples_labels.parquet")
    for pol in policies[1:]:
        hashes[f"labels/events_{pol.name}"] = _write(
            attach_events(labelled, prepared, pol).select(
                "sample_id", "y_range_event", "y_gap_event", "range_thr", "gap_thr", "threshold_policy"),
            out_dir / "labels" / f"events_{pol.name}.parquet")
    hashes["features/market"] = _write(feats, out_dir / "features" / "market.parquet")
    for v, nf in news.items():
        hashes[f"features/news_{v}"] = _write(nf, out_dir / "features" / f"news_{v}.parquet")
    hashes["news/articles_assigned"] = _write(assigned.drop("title"), out_dir / "news" / "articles_assigned.parquet")
    for name, df in views.items():
        hashes[f"datasets/{name}"] = _write(df, out_dir / "datasets" / f"{name}.parquet")

    rep = out_dir / "reports"
    rep.mkdir(parents=True, exist_ok=True)
    excl.write_csv(rep / "exclusions.csv")
    common.write_csv(rep / "common_sample_manifest.csv")
    dups.write_csv(rep / "duplicate_bars.csv")
    news_classes = assigned.group_by("timestamp_class", "effective_class", "demotion_reason",
                                     "eligibility_status").len().sort(pl.all())
    news_classes.write_csv(rep / "news_timestamp_classes.csv")
    # label statistics only OUTSIDE the frozen test partition (owner decision 2026-12-16)
    nontest = base.filter(pl.col("partition") != "test")
    label_summary = pl.DataFrame([{
        "family": fam, "eligible_non_test": nontest.filter(pl.col(str(s["key"])).is_not_null()).height,
        "mean": nontest[str(s["key"])].cast(pl.Float64).mean(), "median": nontest[str(s["key"])].cast(pl.Float64).median(),
        "p90": nontest[str(s["key"])].cast(pl.Float64).quantile(0.9, "linear"),
        "test_partition_rows_excluded_from_stats": base.height - nontest.height,
    } for fam, s in FAMILIES.items()])
    label_summary.write_csv(rep / "label_summary_non_test.csv")
    miss = pl.concat([
        pl.DataFrame({"view": [name] * df.width, "column": df.columns,
                      "null_fraction": [df[c].null_count() / max(1, df.height) for c in df.columns],
                      "rows": [df.height] * df.width})
        for name, df in views.items()])
    miss.write_csv(rep / "feature_missingness.csv")
    split_m = split_manifest(base, cfg["split"].data, cfg["split"].sha256)
    (rep / "split_manifest.json").write_text(json.dumps(split_m, indent=2) + "\n", encoding="utf-8")

    content = {
        "dataset_version": dataset_version, "input": input_label,
        "target_definition_version": tdv, "code_version": code_version(),
        "configs": {k: {"path": v.path, "sha256": v.sha256} for k, v in cfg.items()},
        "source_snapshot_ids": list(inputs.snapshot_ids),
        "input_logical_hashes": {"bars": logical_hash(inputs.bars), "security_master": logical_hash(inputs.security_master),
                                 "news": logical_hash(inputs.news), "coverage": logical_hash(inputs.coverage),
                                 **({"membership": logical_hash(inputs.membership)}
                                    if inputs.membership is not None else {})},
        "row_counts": {"samples": base.height, **{f"datasets/{k}": v.height for k, v in views.items()}},
        "output_logical_hashes": dict(sorted(hashes.items())),
        "reports_logical_hashes": {p.name: logical_hash(pl.read_csv(p)) for p in sorted(rep.glob("*.csv"))},
        "split": split_m,
        "threshold_policies": [p.__dict__ for p in policies],
        "blocked_features": {"sentiment": "D-023 no approved NLP model", "embeddings": "D-023",
                             "benchmark_context": "D-026", "sector_context": "no point-in-time mapping"},
    }
    content_sha = hashlib.sha256(json.dumps(content, sort_keys=True, default=str).encode()).hexdigest()
    manifest = {"content": content, "content_sha256": content_sha,
                "run": {"built_utc": datetime.now(timezone.utc).isoformat(timespec="seconds")}}
    (out_dir / "lineage.json").write_text(json.dumps(manifest, indent=2, default=str) + "\n", encoding="utf-8")
    event(LOG, "build_done", content_sha256=content_sha, samples=base.height, views=len(views))
    return BuildResult(out_dir, manifest, views)
