"""Phase 4 baseline runner over a Phase 3 build directory and a split configuration.

Partitions are (re)assigned from the given split config by target_session (all securities of a
session share a partition). C4 and E1 are fitted only on rows from `fit_partitions` whose target
session precedes the prediction block (static: one fit on the fit partitions). Evaluation
partitions are never used for fitting. Outputs carry an `evidence_status` stamp.
"""

from __future__ import annotations

import hashlib
import json
import platform
import subprocess
from dataclasses import asdict, dataclass
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any, Callable

import numpy as np
import polars as pl

from marketpulse.baselines import metrics as M
from marketpulse.baselines.compare import common_ids, coverage, paired_daily_diff, stationary_bootstrap_mean
from marketpulse.baselines.continuous import (FitError, c0_persistence, c1_trailing_mean, c2_trailing_median,
                                              c3_ewma, fit_c4, predict_c4)
from marketpulse.baselines.events import build_features, e0_frequency, fit_e1, predict_e1
from marketpulse.core.logging import event, get_logger
from marketpulse.datasets.splits import assign_partition
from marketpulse.lineage.manifest import code_version, logical_hash

LOG = get_logger("marketpulse.phase4")
ROOT = Path(__file__).resolve().parents[3]
CONT_TASKS = ("RANGE_CONT", "GAP_CONT")
EVENT_TASKS = ("RANGE_EVENT", "GAP_EVENT")
EVENT_SERIES = {"RANGE_EVENT": "RANGE_CONT", "GAP_EVENT": "GAP_CONT"}
EVAL_PARTITIONS = ("validation", "test")


@dataclass
class RunSpec:
    build_dir: Path
    cfg: dict[str, Any]
    cfg_sha256: str
    split_cfg: dict[str, Any]
    split_sha256: str
    schedule: dict[str, Any]
    out_dir: Path
    evidence_status: str
    command: str


def git_revision() -> dict[str, Any]:
    try:
        rev = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip()
        dirty = bool(subprocess.run(["git", "status", "--porcelain"], cwd=ROOT, capture_output=True, text=True).stdout.strip())
        return {"revision": rev, "dirty": dirty}
    except (OSError, subprocess.CalledProcessError):
        return {"revision": None, "dirty": None}


def _blocks(eval_sessions: list[date], schedule: dict[str, Any]) -> list[tuple[date | None, date | None]]:
    """(start, end) target-session blocks; static = one block covering everything."""
    if schedule.get("type", "static") == "static" or not eval_sessions:
        return [(None, None)]
    every = int(schedule["refit_every_sessions"])
    s = sorted(set(eval_sessions))
    return [(s[i], s[min(i + every, len(s)) - 1]) for i in range(0, len(s), every)]


def _scheduled(view: pl.DataFrame, schedule: dict[str, Any], fit_partitions: list[str],
               fit_predict: Callable[[pl.DataFrame, pl.DataFrame], pl.DataFrame]) -> tuple[pl.DataFrame, list[dict[str, Any]]]:
    """Fit on allowed rows with target_session < block start; predict the block. Returns preds + fit log."""
    allowed = list(fit_partitions) + list(schedule.get("also_fit_on", []))
    blocks = _blocks(view.filter(~pl.col("partition").is_in(fit_partitions))["target_session"].to_list(), schedule)
    out, log = [], []
    for start, end in blocks:
        train = view.filter(pl.col("partition").is_in(allowed))
        target = view
        if start is not None:
            train = train.filter(pl.col("target_session") < start)
            target = view.filter(pl.col("target_session").is_between(start, end))
        bad = set(train["partition"].unique().to_list()) - set(allowed)
        assert not bad, f"training rows from forbidden partitions {bad}"
        if start is not None and train.height:
            assert train["target_session"].max() < start  # type: ignore[operator]
        preds = fit_predict(train, target)
        log.append({"block_start": str(start), "block_end": str(end), "n_train_rows": train.height})
        out.append(preds)
    return pl.concat(out, how="diagonal"), log


def _fit_reason_rows(target: pl.DataFrame, model: str, reason: str, value_col: str) -> pl.DataFrame:
    return target.select("sample_id", pl.lit(model).alias("model"), pl.lit(None, pl.Float64).alias(value_col),
                         pl.lit(reason).alias("reason"))


def run_continuous(task: str, view: pl.DataFrame, feats: pl.DataFrame, spec: RunSpec, fits: dict[str, Any]) -> pl.DataFrame:
    c = spec.cfg["continuous"]
    s = c["series"][task]
    ov, prefix, label = s["origin_value"], s["stat_prefix"], s["label"]
    fcols = [ov] + [f"{prefix}_mean_{w}" for w in c["C1"]["windows"]] + [f"{prefix}_median_{w}" for w in c["C2"]["windows"]]
    vf = view.join(feats.select("security_id", pl.col("session_date").alias("forecast_origin_session"), *fcols),
                   on=["security_id", "forecast_origin_session"], how="left")
    parts = [c0_persistence(vf, ov)]
    parts += [c1_trailing_mean(vf, prefix, w) for w in c["C1"]["windows"]]
    parts += [c2_trailing_median(vf, prefix, w) for w in c["C2"]["windows"]]
    parts += [c3_ewma(view, feats, ov, span) for span in c["C3"]["spans"]]
    c4 = c["C4"]
    for retr in [c4["retransform_primary"]] + list(c4["retransform_variants"]):
        name = "C4_har_inspired" + ("" if retr == "median" else f"_{retr}")

        def fp(train: pl.DataFrame, target: pl.DataFrame, retr: str = retr, name: str = name) -> pl.DataFrame:
            allowed = list(spec.schedule["fit_partitions"]) + list(spec.schedule.get("also_fit_on", []))
            try:
                f = fit_c4(train, feats, ov, label, allowed, float(c4["max_condition_number"]))
            except FitError as exc:
                fits.setdefault(f"{task}:{name}", []).append({"error": exc.reason})
                return _fit_reason_rows(target, name, exc.reason, "yhat")
            pred, clipped = predict_c4(target, feats, ov, f, retr)
            fits.setdefault(f"{task}:{name}", []).append({**asdict(f), "clipped_negative": clipped})
            return pred

        p, blog = _scheduled(view, spec.schedule, spec.schedule["fit_partitions"], fp)
        fits.setdefault(f"{task}:{name}:schedule", blog)
        parts.append(p)
    preds = pl.concat(parts, how="diagonal")
    meta = view.select("sample_id", "security_id", "forecast_origin_session", "target_session", "partition",
                       pl.col(label).alias("y"))
    return preds.join(meta, on="sample_id", how="left").with_columns(task=pl.lit(task))


def run_event(task: str, view: pl.DataFrame, feats: pl.DataFrame, spec: RunSpec, fits: dict[str, Any]) -> pl.DataFrame:
    e = spec.cfg["events"]
    label = e["label"][task]
    e0 = e["E0"]
    parts = [e0_frequency(view, label, int(e0["window_prior_labels"]), int(e0["min_prior_labels"]),
                          float(e0["smoothed"]["alpha"]), float(e0["smoothed"]["beta"]),
                          int(e0.get("smoothed_min_prior_labels", 0)))]
    e1 = e["E1"]
    fspec = e1["features"][task]
    need = sorted({f["num"] for f in fspec} - set(view.columns))
    vf = view.join(feats.select("security_id", pl.col("session_date").alias("forecast_origin_session"), *need),
                   on=["security_id", "forecast_origin_session"], how="left")
    feat_all = build_features(vf, fspec)

    def fp(train: pl.DataFrame, target: pl.DataFrame) -> pl.DataFrame:
        tr = train.filter(pl.col(label).is_not_null())
        try:
            f = fit_e1(feat_all.filter(pl.col("sample_id").is_in(tr["sample_id"].implode())).sort("sample_id"),
                       tr.sort("sample_id")[label].cast(pl.Int64).to_numpy(), float(e1["l2_C"]),
                       int(e1["max_iter"]), float(e1["tol"]), float(e1["separation_coef_abs_limit"]))
        except FitError as exc:
            fits.setdefault(f"{task}:E1_logistic", []).append({"error": exc.reason})
            return _fit_reason_rows(target, "E1_logistic", exc.reason, "p")
        fits.setdefault(f"{task}:E1_logistic", []).append(asdict(f))
        tf = target.select("sample_id").join(feat_all, on="sample_id", how="left")
        return predict_e1(tf, f)

    p, blog = _scheduled(view, spec.schedule, spec.schedule["fit_partitions"], fp)
    fits.setdefault(f"{task}:E1_logistic:schedule", blog)
    parts.append(p)
    preds = pl.concat(parts, how="diagonal")
    meta = view.select("sample_id", "security_id", "forecast_origin_session", "target_session", "partition",
                       pl.col(label).cast(pl.Float64).alias("y"))
    return preds.join(meta, on="sample_id", how="left").with_columns(task=pl.lit(task))


def _cont_metrics(preds: pl.DataFrame, task: str, boot: dict[str, Any]) -> tuple[list[dict[str, Any]], list[dict[str, Any]], list[dict[str, Any]]]:
    rows, per_sec, head = [], [], []
    models = sorted(preds["model"].unique().to_list())
    for part in EVAL_PARTITIONS:
        pp = preds.filter(pl.col("partition") == part)
        if pp.height == 0:
            continue
        ids = pp["sample_id"].unique()
        for m in models:
            d = pp.filter((pl.col("model") == m) & pl.col("yhat").is_not_null() & pl.col("y").is_not_null())
            n_elig = pp.filter(pl.col("model") == m).height
            if d.height == 0:
                rows.append({"task": task, "partition": part, "model": m, "eligible": n_elig, "forecasts": 0})
                continue
            y, yh = d["y"].to_numpy(), d["yhat"].to_numpy()
            # sorted, order-stable aggregation: float summation order must not depend on hash-group order
            sec = d.sort("security_id", "sample_id").group_by("security_id", maintain_order=True).agg(
                mae=(pl.col("y") - pl.col("yhat")).abs().mean(),
                rmse=((pl.col("y") - pl.col("yhat")) ** 2).mean().sqrt(), n=pl.len()).sort("security_id")
            per_sec += [{"task": task, "partition": part, "model": m, **r} for r in sec.sort("security_id").to_dicts()]
            rows.append({"task": task, "partition": part, "model": m, "eligible": n_elig, "forecasts": d.height,
                         "coverage": d.height / n_elig, "securities": d["security_id"].n_unique(),
                         "first_target": str(d["target_session"].min()), "last_target": str(d["target_session"].max()),
                         "mae_pooled": M.mae(y, yh), "rmse_pooled": M.rmse(y, yh),
                         "mae_macro": float(sec["mae"].mean())})
        common = common_ids(pp, models, ids)
        err = pp.filter(pl.col("sample_id").is_in(common.implode())).with_columns(abs_err=(pl.col("y") - pl.col("yhat")).abs())
        c0 = err.filter(pl.col("model") == "C0_persistence")["abs_err"].mean() if common.len() else None
        for m in models:
            d = err.filter(pl.col("model") == m)
            if d.height == 0:
                continue
            diff = paired_daily_diff(err, m, "C0_persistence", "abs_err")
            lo, hi = (stationary_bootstrap_mean(diff, boot["mean_block_length"], boot["draws"], boot["seed"])
                      if m != "C0_persistence" else (0.0, 0.0))
            mae_m = float(d["abs_err"].mean())
            head.append({"task": task, "partition": part, "model": m, "common_rows": common.len(), "mae_common": mae_m,
                         "rel_mae_vs_C0": (1 - mae_m / c0) if c0 else None,
                         "mae_diff_vs_C0_daily_mean": float(diff.mean()) if diff.size else None,
                         "ci95_lo": lo, "ci95_hi": hi, "dates": int(diff.size)})
    return rows, per_sec, head


def _event_metrics(preds: pl.DataFrame, task: str, bins: int, clip: float) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    rows, rel = [], []
    models = sorted(preds["model"].unique().to_list())
    thresholds: dict[str, float | None] = {}
    val = preds.filter((pl.col("partition") == "validation") & pl.col("p").is_not_null() & pl.col("y").is_not_null())
    for m in models:
        v = val.filter(pl.col("model") == m)
        thresholds[m] = M.select_threshold_max_f1(v["y"].to_numpy(), v["p"].to_numpy()) if v.height else None
    for part in EVAL_PARTITIONS:
        pp = preds.filter(pl.col("partition") == part)
        for m in models:
            all_m = pp.filter(pl.col("model") == m)
            d = all_m.filter(pl.col("p").is_not_null() & pl.col("y").is_not_null())
            if all_m.height == 0:
                continue
            r: dict[str, Any] = {"task": task, "partition": part, "model": m, "eligible": all_m.height, "forecasts": d.height}
            if d.height:
                y, p = d["y"].to_numpy(), d["p"].to_numpy()
                r.update({"positives": int(y.sum()), "negatives": int(y.size - y.sum()), "prevalence": float(y.mean()),
                          "brier": M.brier(y, p), "log_loss": M.log_loss(y, p, clip), "pr_auc": M.average_precision(y, p),
                          "roc_auc": M.roc_auc(y, p), "securities": d["security_id"].n_unique(),
                          "validation_threshold": thresholds[m]})
                if thresholds[m] is not None and part == "test":
                    r.update({f"secondary_{k}": v for k, v in M.thresholded(y, p, thresholds[m]).items() if k != "threshold"})
                rel += [{"task": task, "partition": part, "model": m, **b} for b in M.reliability_table(y, p, bins)]
            rows.append(r)
    return rows, rel


def _write_csv(rows: list[dict[str, Any]], path: Path) -> str:
    df = pl.DataFrame(rows) if rows else pl.DataFrame({"empty": []})
    df.write_csv(path)
    return logical_hash(df)


def run_baselines(spec: RunSpec) -> dict[str, Any]:
    out = spec.out_dir
    for sub in ("predictions", "diagnostics"):
        (out / sub).mkdir(parents=True, exist_ok=True)
    feats = pl.read_parquet(spec.build_dir / spec.cfg["phase3_inputs"]["market_features"])
    views = {t: assign_partition(pl.read_parquet(spec.build_dir / p), spec.split_cfg)
             for t, p in spec.cfg["phase3_inputs"]["views"].items()}
    fits: dict[str, Any] = {}
    all_preds: dict[str, pl.DataFrame] = {}
    for t in CONT_TASKS:
        all_preds[t] = run_continuous(t, views[t], feats, spec, fits)
    for t in EVENT_TASKS:
        all_preds[t] = run_event(t, views[t], feats, spec, fits)
    ev = spec.cfg["evaluation"]
    cont_rows, per_sec, head, ev_rows, rel = [], [], [], [], []
    for t in CONT_TASKS:
        a, b, c = _cont_metrics(all_preds[t], t, ev["bootstrap"])
        cont_rows += a
        per_sec += b
        head += c
    for t in EVENT_TASKS:
        a, b = _event_metrics(all_preds[t], t, int(ev["reliability_bins"]), float(ev["log_loss_clip"]))
        ev_rows += a
        rel += b
    stamp = pl.lit(spec.evidence_status).alias("evidence_status")
    hashes: dict[str, str] = {}
    for t, p in all_preds.items():
        df = p.with_columns(stamp).sort("model", "sample_id")
        df.write_parquet(out / "predictions" / f"{t}.parquet")
        hashes[f"predictions/{t}"] = logical_hash(df)
    errs = pl.concat([all_preds[t].filter(pl.col("yhat").is_not_null() & pl.col("y").is_not_null())
                      .with_columns(abs_err=(pl.col("y") - pl.col("yhat")).abs(), sq_err=(pl.col("y") - pl.col("yhat")) ** 2)
                      for t in CONT_TASKS]).with_columns(stamp).sort("task", "model", "sample_id")
    errs.write_parquet(out / "forecast_errors.parquet")
    hashes["forecast_errors"] = logical_hash(errs)
    stamp_rows = lambda rows: [{"evidence_status": spec.evidence_status, **r} for r in rows]  # noqa: E731
    hashes["baseline_metrics_continuous"] = _write_csv(stamp_rows(cont_rows), out / "baseline_metrics_continuous.csv")
    hashes["baseline_head_to_head_continuous"] = _write_csv(stamp_rows(head), out / "baseline_head_to_head_continuous.csv")
    hashes["baseline_metrics_events"] = _write_csv(stamp_rows(ev_rows), out / "baseline_metrics_events.csv")
    hashes["per_security_metrics"] = _write_csv(stamp_rows(per_sec), out / "per_security_metrics.csv")
    hashes["reliability_tables"] = _write_csv(stamp_rows(rel), out / "diagnostics" / "reliability_tables.csv")
    cov = pl.concat([coverage(all_preds[t]).with_columns(task=pl.lit(t)) for t in all_preds]).with_columns(stamp)
    cov.write_csv(out / "coverage_and_exclusions.csv")
    hashes["coverage_and_exclusions"] = logical_hash(cov)
    (out / "diagnostics" / "fits.json").write_text(json.dumps(fits, indent=1, default=str, sort_keys=True) + "\n",
                                                  encoding="utf-8")
    hashes["diagnostics/fits"] = hashlib.sha256(json.dumps(fits, sort_keys=True, default=str).encode()).hexdigest()
    p3 = json.loads((spec.build_dir / "lineage.json").read_text(encoding="utf-8"))
    content = {
        "evidence_status": spec.evidence_status,
        "source_revision": git_revision()["revision"],
        "code_version": code_version(),
        "phase3_dataset": {"dataset_version": p3["content"]["dataset_version"], "input": p3["content"]["input"],
                           "content_sha256": p3["content_sha256"]},
        "baseline_config_sha256": spec.cfg_sha256,
        "split_sha256": spec.split_sha256, "split_boundaries": spec.split_cfg["boundaries"],
        "schedule": spec.schedule,
        "dependencies": {"python": platform.python_version(), "polars": pl.__version__, "numpy": np.__version__},
        "rows": {t: p.height for t, p in all_preds.items()},
        "output_logical_hashes": dict(sorted(hashes.items())),
    }
    sha = hashlib.sha256(json.dumps(content, sort_keys=True, default=str).encode()).hexdigest()
    manifest = {"content": content, "content_sha256": sha,
                "run": {"command": spec.command, "run_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                        "git": git_revision()}}
    (out / "run_manifest.json").write_text(json.dumps(manifest, indent=2, default=str) + "\n", encoding="utf-8")
    event(LOG, "phase4_run_done", content_sha256=sha, evidence=spec.evidence_status)
    return manifest
