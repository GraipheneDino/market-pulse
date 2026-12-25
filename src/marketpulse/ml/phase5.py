"""Phase 5 runner: market-only ML (PHASE_5_SPECIFICATION v1.1).

select   rolling-origin folds (fit/eval inside train, plus the frozen validation fold); M1 grid and
         M2 random search; selection score = mean primary loss over folds, tie-break = VAL fold.
fit      refit each candidate family's best configuration on the train partition; predict every
         partition; q90 (continuous tasks) with LightGBM quantile; permutation importance on validation.
freeze   validation-only comparison with the Phase 4 references, the D-046 precision rule, regime
         cut-points frozen on train, and every hash the test evaluation will rely on.
evaluate test metrics, the 4 primary comparisons (DM-HAC, stationary bootstrap, Holm, TOST),
         secondary comparisons and slices. Only after a logged unlock (ml.testlock), except on the
         synthetic fixture.
Test labels are nulled by the label firewall (`ml.tasks.load_view`) everywhere except `evaluate`.
"""

from __future__ import annotations

import hashlib
import json
import platform
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import numpy as np
import polars as pl

from marketpulse.baselines import metrics as M
from marketpulse.baselines.compare import stationary_bootstrap_mean
from marketpulse.core.logging import event, get_logger
from marketpulse.evaluation import inference as INF
from marketpulse.evaluation import intervals as IV
from marketpulse.evaluation import regimes as RG
from marketpulse.lineage.manifest import code_version, logical_hash
from marketpulse.ml import design as D
from marketpulse.ml import folds as FO
from marketpulse.ml import gbm as G
from marketpulse.ml import linear as L
from marketpulse.ml import search as SE
from marketpulse.ml.tasks import TASKS, Task, label_array, load_view
from marketpulse.ml.testlock import git_state

LOG = get_logger("marketpulse.phase5")
EVIDENCE_REAL = "REAL - FNSPID Track R universe v2, non-commercial research (see docs/PHASE_5_GATE_DECISION.md)"
EVIDENCE_SYNTHETIC = "SYNTHETIC - NOT PERFORMANCE EVIDENCE"
PRED_COLS = ("sample_id", "security_id", "forecast_origin_session", "target_session", "partition")


@dataclass
class Spec:
    root: Path
    cfg: dict[str, Any]
    cfg_sha256: str
    split_cfg: dict[str, Any]
    split_sha256: str
    build_dir: Path
    phase4_pred_dir: Path
    reports: Path
    data_out: Path
    evidence: str
    preregistration: str | None = None
    command: str = ""
    synthetic: bool = False
    extra: dict[str, Any] = field(default_factory=dict)


@dataclass
class TaskData:
    task: Task
    frame: pl.DataFrame
    y: np.ndarray
    partition: np.ndarray
    target: np.ndarray
    X: dict[str, np.ndarray]
    names: dict[str, list[str]]


# ----------------------------------------------------------------------------- helpers
def loss_rows(kind: str, y: np.ndarray, pred: np.ndarray) -> np.ndarray:
    return np.abs(y - pred) if kind == "continuous" else (pred - y) ** 2


def _json(path: Path, obj: Any) -> str:
    path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(obj, indent=1, sort_keys=True, default=str)
    path.write_text(text + "\n", encoding="utf-8")
    return hashlib.sha256(text.encode()).hexdigest()


def _csv(df: pl.DataFrame, path: Path) -> str:
    path.parent.mkdir(parents=True, exist_ok=True)
    df.write_csv(path)
    return logical_hash(df)


def market_feature_table(spec: Spec) -> pl.DataFrame:
    return pl.read_parquet(spec.build_dir / "features" / "market.parquet")


def load_task_data(spec: Spec, task: Task, feats: pl.DataFrame, feature_sets: list[str],
                   reveal_test: bool = False, extra_frame: pl.DataFrame | None = None,
                   extra_names: list[str] | None = None) -> TaskData:
    view = load_view(spec.build_dir, task, spec.split_cfg, reveal_test=reveal_test)
    frame = D.prepare(view, feats, task)
    if extra_frame is not None:
        frame = frame.join(extra_frame, on="sample_id", how="left").sort("sample_id")
    mcols = D.market_columns(feats)
    names: dict[str, list[str]] = {}
    for fs in feature_sets:          # "F2", "F2+N" (market + news extras) or "NEWS_ONLY" (calendar + news extras)
        base = fs.split("+")[0]
        names[fs] = D.feature_names(task, base, mcols, extra_names if ("+" in fs or base == "NEWS_ONLY") else None)
    X = {fs: D.matrix(frame, n) for fs, n in names.items()}
    return TaskData(task, frame, label_array(frame, task), frame["partition"].to_numpy(),
                    frame["target_session"].to_numpy().astype("datetime64[D]"), X, names)


def fit_predict_m1(kind: str, Xf: np.ndarray, yf: np.ndarray, Xp: np.ndarray, lam: float,
                   eps_q: float) -> tuple[np.ndarray, Any]:
    if kind == "continuous":
        f = L.fit_ridge(Xf, yf, lam, eps_q)
        return L.predict_ridge(f, Xp), f
    f2 = L.fit_logit(Xf, yf, lam)
    return L.predict_logit(f2, Xp), f2


# ----------------------------------------------------------------------------- selection
def select_task(spec: Spec, td: TaskData) -> list[dict[str, Any]]:
    cfg, task = spec.cfg, td.task
    kind = task.kind
    folds = FO.make_folds(cfg["folds"])
    ok = np.isfinite(td.y)
    masks = [FO.fold_masks(td.partition, td.target, f) for f in folds]
    rows: list[dict[str, Any]] = []
    m1 = cfg["models"]["M1"]
    grid = m1["continuous"]["lambda_grid"] if kind == "continuous" else m1["event"]["lambda_grid"]
    eps_q = float(m1["continuous"].get("eps_quantile", 0.01))
    for fs in m1["feature_sets"]:
        for lam in grid:
            for fold, (fit, ev) in zip(folds, masks):
                fm, em = fit & ok, ev & ok
                t0 = time.time()
                pred, _ = fit_predict_m1(kind, td.X[fs][fm], td.y[fm], td.X[fs][em], float(lam), eps_q)
                rows.append({"task": task.name, "model": "M1", "feature_set": fs, "config_id": f"lam={lam:g}",
                             "fold": fold.name, "n_fit": int(fm.sum()), "n_eval": int(em.sum()),
                             "loss": float(loss_rows(kind, td.y[em], pred).mean()), "best_iteration": None,
                             "seconds": round(time.time() - t0, 2)})
    m2 = cfg["models"]["M2"]
    configs = SE.sample_configs(int(m2["budget"]), int(m2["search_seed"]), m2["ranges"])
    fixed = dict(m2.get("fixed", {}))
    max_bin = int(fixed.get("max_bin", 255))
    for fs in m2["feature_sets"]:
        for fold, (fit, ev) in zip(folds, masks):
            fm, em = fit & ok, ev & ok
            dtrain = G.dataset(td.X[fs][fm], td.y[fm], max_bin)
            deval = G.dataset(td.X[fs][em], td.y[em], max_bin, reference=dtrain)
            for c in configs:
                t0 = time.time()
                params = G.params_for(kind, SE.strip_id(c), fixed, int(cfg["seed"]), int(cfg["threads"]))
                r = G.train(params, dtrain, deval, int(m2["max_rounds"]), int(m2["early_stopping_rounds"]), kind)
                pred = G.predict(r, td.X[fs][em])
                rows.append({"task": task.name, "model": "M2", "feature_set": fs, "config_id": c["config_id"],
                             "fold": fold.name, "n_fit": int(fm.sum()), "n_eval": int(em.sum()),
                             "loss": float(loss_rows(kind, td.y[em], pred).mean()),
                             "best_iteration": r.best_iteration, "seconds": round(time.time() - t0, 2)})
                event(LOG, "m2_fold_done", task=task.name, fold=fold.name, config=c["config_id"],
                      loss=rows[-1]["loss"], best_iteration=r.best_iteration, seconds=rows[-1]["seconds"])
            del dtrain, deval
    return rows


def summarise_selection(rows: pl.DataFrame) -> tuple[pl.DataFrame, dict[str, Any]]:
    """Per configuration: mean loss over folds (score) and the VAL-fold loss (tie-break)."""
    summ = (rows.group_by("task", "model", "feature_set", "config_id")
            .agg(score=pl.col("loss").mean(), n_folds=pl.len(),
                 val_loss=pl.col("loss").filter(pl.col("fold") == "VAL").first(),
                 median_best_iteration=pl.col("best_iteration").filter(pl.col("best_iteration").is_not_null()).median())
            .sort("task", "score", "val_loss", "model", "feature_set", "config_id"))
    chosen: dict[str, Any] = {}
    for task in summ["task"].unique(maintain_order=True).to_list():
        t = summ.filter(pl.col("task") == task)
        cands = {}
        for (model, fs), g in t.group_by("model", "feature_set", maintain_order=True):
            best = g.sort("score", "val_loss", "config_id").row(0, named=True)
            cands[f"{model}_{fs}"] = best
        order = sorted(cands.items(), key=lambda kv: (kv[1]["score"], kv[1]["val_loss"], kv[0]))
        chosen[task] = {"candidates": {k: v for k, v in order}, "selected": order[0][0]}
    return summ, chosen


# ----------------------------------------------------------------------------- final fit
def _m2_config(spec: Spec, config_id: str) -> dict[str, Any]:
    m2 = spec.cfg["models"]["M2"]
    for c in SE.sample_configs(int(m2["budget"]), int(m2["search_seed"]), m2["ranges"]):
        if c["config_id"] == config_id:
            return c
    raise KeyError(config_id)


def fit_task(spec: Spec, td: TaskData, choice: dict[str, Any]) -> tuple[pl.DataFrame, dict[str, Any], list[dict[str, Any]]]:
    cfg, task, kind = spec.cfg, td.task, td.task.kind
    ok = np.isfinite(td.y)
    tr = FO.final_fit_mask(td.partition) & ok
    if set(np.unique(td.partition[tr]).tolist()) != {"train"}:
        raise FO.FitIsolationError("final fit rows must all be train-partition rows")
    m2 = cfg["models"]["M2"]
    fixed = dict(m2.get("fixed", {}))
    max_bin = int(fixed.get("max_bin", 255))
    preds: dict[str, np.ndarray] = {}
    info: dict[str, Any] = {"n_train": int(tr.sum()), "train_target_max": str(td.target[tr].max()), "models": {}}
    fitted: dict[str, Any] = {}
    for name, cand in choice["candidates"].items():
        model, fs = name.split("_", 1)
        if model == "M1":
            lam = float(cand["config_id"].split("=")[1])
            p, f = fit_predict_m1(kind, td.X[fs][tr], td.y[tr], td.X[fs], lam,
                                  float(cfg["models"]["M1"]["continuous"].get("eps_quantile", 0.01)))
            fitted[name] = ("M1", fs, f)
            info["models"][name] = {"config": cand["config_id"], "feature_set": fs, "n_features": len(td.names[fs])}
        else:
            c = _m2_config(spec, cand["config_id"])
            rounds = max(1, int(round(float(cand["median_best_iteration"]))))
            params = G.params_for(kind, SE.strip_id(c), fixed, int(cfg["seed"]), int(cfg["threads"]))
            r = G.train(params, G.dataset(td.X[fs][tr], td.y[tr], max_bin), None, rounds, None, kind)
            p = G.predict(r, td.X[fs], num_iteration=rounds)
            fitted[name] = ("M2", fs, r)
            info["models"][name] = {"config": c, "rounds": rounds, "feature_set": fs, "n_features": len(td.names[fs])}
        preds[name] = p
    if task.kind == "continuous" and task.name in cfg["quantile"]["tasks"]:
        best_m2 = next(k for k in choice["candidates"] if k.startswith("M2_"))
        fs = best_m2.split("_", 1)[1]
        c = _m2_config(spec, choice["candidates"][best_m2]["config_id"])
        val = (td.partition == "validation") & ok
        params = G.params_for("quantile", SE.strip_id(c), fixed, int(cfg["seed"]), int(cfg["threads"]),
                              alpha=float(cfg["quantile"]["alpha"]))
        dtr = G.dataset(td.X[fs][tr], td.y[tr], max_bin)
        r = G.train(params, dtr, G.dataset(td.X[fs][val], td.y[val], max_bin, reference=dtr),
                    int(m2["max_rounds"]), int(m2["early_stopping_rounds"]), "quantile")
        name = f"{best_m2}_q90"
        preds[name] = G.predict(r, td.X[fs])
        info["models"][name] = {"config": c, "rounds": r.best_iteration, "feature_set": fs,
                                "early_stopping": "validation partition (pinball 0.9)"}
    if task.kind == "continuous":
        for k in list(preds):
            neg = int((preds[k] < 0).sum())
            preds[k] = np.maximum(preds[k], 0.0)
            info["models"][k]["clipped_negative"] = neg
    else:
        for k in list(preds):
            preds[k] = np.clip(preds[k], 1e-9, 1 - 1e-9)
    base = td.frame.select(*PRED_COLS)
    out = pl.concat([base.with_columns(model=pl.lit(k), value=pl.Series(v, dtype=pl.Float64)) for k, v in sorted(preds.items())])
    out = out.with_columns(task=pl.lit(task.name), evidence_status=pl.lit(spec.evidence)).sort("model", "sample_id")
    imp = permutation_importance(spec, td, fitted[choice["selected"]], choice["selected"])
    return out, info, imp


def permutation_importance(spec: Spec, td: TaskData, fitted: tuple[str, str, Any], name: str,
                           max_rows: int = 30000) -> list[dict[str, Any]]:
    """Increase in primary loss when one feature is permuted, on VALIDATION rows only (association)."""
    kind = td.task.kind
    model, fs, obj = fitted
    val = np.flatnonzero((td.partition == "validation") & np.isfinite(td.y))
    rng = np.random.default_rng(int(spec.cfg["seed"]))
    if val.size > max_rows:
        val = np.sort(rng.choice(val, max_rows, replace=False))
    X, y = td.X[fs][val].copy(), td.y[val]

    def pred(Z: np.ndarray) -> np.ndarray:
        if model == "M1":
            return L.predict_ridge(obj, Z) if kind == "continuous" else L.predict_logit(obj, Z)
        return G.predict(obj, Z, num_iteration=obj.rounds_trained)

    base = float(loss_rows(kind, y, pred(X)).mean())
    out = []
    for j, n in enumerate(td.names[fs]):
        Z = X.copy()
        Z[:, j] = Z[rng.permutation(Z.shape[0]), j]
        out.append({"task": td.task.name, "model": name, "feature": n, "base_loss": base,
                    "permuted_loss": float(loss_rows(kind, y, pred(Z)).mean())})
    for r in out:
        r["increase"] = r["permuted_loss"] - r["base_loss"]
    return sorted(out, key=lambda r: -r["increase"])


# ----------------------------------------------------------------------------- references
def reference_predictions(spec: Spec, task: Task, models: list[str]) -> pl.DataFrame:
    """Phase 4 predictions for `models`, WITHOUT their stored labels (labels always come from the view)."""
    p = pl.read_parquet(spec.phase4_pred_dir / f"{task.name}.parquet")
    col = "yhat" if task.kind == "continuous" else "p"
    return (p.filter(pl.col("model").is_in(models))
            .select("sample_id", "model", pl.col(col).alias("value"), "reason"))


def q0_predictions(spec: Spec, task: Task) -> pl.DataFrame:
    """Q0 = trailing-252 empirical q90 (threshold k = 227 of 252 at the origin), read from the event view."""
    ev = TASKS["RANGE_EVENT" if task.series == "range" else "GAP_EVENT"]
    thr = pl.read_parquet(spec.build_dir / "datasets" / ev.family / "market_only.parquet", columns=["sample_id", str(ev.threshold)])
    return thr.select("sample_id", pl.lit("Q0_trailing252_q90").alias("model"), pl.col(str(ev.threshold)).alias("value"),
                      pl.when(pl.col(str(ev.threshold)).is_null()).then(pl.lit("insufficient_history")).alias("reason"))


def labelled(frame: pl.DataFrame, task: Task) -> pl.DataFrame:
    return frame.select(*PRED_COLS, pl.col(task.label).cast(pl.Float64).alias("y"),
                        pl.col("range_log_mean_20").alias("_regime_input"))


def ml_q90_model(models: list[str]) -> str | None:
    """The ML q90 model (e.g. M2_F2_q90). Q0_trailing252_q90 also ends in "_q90" and must be excluded (D-057)."""
    return next((m for m in sorted(models) if m.endswith("_q90") and not m.startswith("Q0")), None)


def all_predictions(spec: Spec, task: Task, ml: pl.DataFrame, refs: list[str]) -> pl.DataFrame:
    r = reference_predictions(spec, task, refs)
    parts = [ml.select("sample_id", "model", "value").with_columns(reason=pl.lit(None, pl.Utf8)),
             r.select("sample_id", "model", "value", "reason")]
    if task.kind == "continuous":
        parts.append(q0_predictions(spec, task))
    return pl.concat(parts, how="vertical_relaxed")


def common_rows(preds: pl.DataFrame, models: list[str], rows: pl.DataFrame) -> pl.DataFrame:
    """Rows (with y) on which every model in `models` has a forecast."""
    ok = (preds.filter(pl.col("model").is_in(models) & pl.col("value").is_not_null())
          .group_by("sample_id").agg(n=pl.col("model").n_unique()).filter(pl.col("n") == len(models)).select("sample_id"))
    return rows.join(ok, on="sample_id", how="inner").filter(pl.col("y").is_not_null())


def paired(preds: pl.DataFrame, rows: pl.DataFrame, a: str, b: str, kind: str) -> pl.DataFrame:
    """Common rows of models a and b with per-row losses la, lb (sorted by target session, sample id)."""
    pa = preds.filter(pl.col("model") == a).select("sample_id", pl.col("value").alias("va"))
    pb = preds.filter(pl.col("model") == b).select("sample_id", pl.col("value").alias("vb"))
    j = rows.join(pa, on="sample_id").join(pb, on="sample_id").drop_nulls(["y", "va", "vb"])
    if kind == "continuous":
        j = j.with_columns(la=(pl.col("y") - pl.col("va")).abs(), lb=(pl.col("y") - pl.col("vb")).abs())
    elif kind == "pinball50":                               # research plan P1/P2: pinball at tau 0.5 = MAE / 2
        j = j.with_columns(la=0.5 * (pl.col("y") - pl.col("va")).abs(), lb=0.5 * (pl.col("y") - pl.col("vb")).abs())
    elif kind == "event":
        j = j.with_columns(la=(pl.col("va") - pl.col("y")) ** 2, lb=(pl.col("vb") - pl.col("y")) ** 2)
    else:                                                   # pinball at tau = 0.9
        u_a, u_b = pl.col("y") - pl.col("va"), pl.col("y") - pl.col("vb")
        j = j.with_columns(la=pl.max_horizontal(0.9 * u_a, -0.1 * u_a), lb=pl.max_horizontal(0.9 * u_b, -0.1 * u_b))
    return j.sort("target_session", "sample_id")


def daily_diff(j: pl.DataFrame) -> np.ndarray:
    """d_t = mean_i (L_ref - L_model) per target session, with ref = column `lb`, model = `la`."""
    return (j.group_by("target_session", maintain_order=True).agg(d=(pl.col("lb") - pl.col("la")).mean())
            .sort("target_session")["d"].to_numpy())


def compare(j: pl.DataFrame, boot: dict[str, Any], delta: float | None, attainable: bool | None) -> dict[str, Any]:
    if j.height == 0:
        return {"rows": 0, "dates": 0, "loss_model": None, "loss_reference": None, "mean_daily_diff_ref_minus_model": None,
                "rel_improvement": None, "boot_ci95_lo": None, "boot_ci95_hi": None, "rel_ci95_lo": None, "rel_ci95_hi": None,
                "dm_p_two_sided": float("nan"), "note": "no common rows"}
    d = daily_diff(j)
    ref_loss = float(j["lb"].mean())
    model_loss = float(j["la"].mean())
    dm = INF.diebold_mariano(d)
    lo, hi = stationary_bootstrap_mean(d, float(boot["mean_block_length"]), int(boot["draws"]), int(boot["seed"]))
    out: dict[str, Any] = {"rows": int(j.height), "dates": int(d.size), "loss_model": model_loss, "loss_reference": ref_loss,
                           "mean_daily_diff_ref_minus_model": float(d.mean()) if d.size else None,
                           "rel_improvement": float(d.mean()) / ref_loss if ref_loss else None,
                           "boot_ci95_lo": lo, "boot_ci95_hi": hi,
                           "rel_ci95_lo": lo / ref_loss if ref_loss else None, "rel_ci95_hi": hi / ref_loss if ref_loss else None,
                           **{f"dm_{k}": v for k, v in dm.as_dict().items()}}
    if delta is not None:
        t = INF.tost(d, ref_loss, delta)
        out.update({f"tost_{k}": v for k, v in t.as_dict().items()})
        out["equivalence_attainable"] = attainable
    return out


# ----------------------------------------------------------------------------- freeze
def freeze_task(spec: Spec, task: Task, frame: pl.DataFrame, ml: pl.DataFrame, choice: dict[str, Any]) -> dict[str, Any]:
    ev = spec.cfg["evaluation"]
    refs_cfg = spec.cfg["references"][task.name]
    refs = [refs_cfg["primary"], *refs_cfg.get("co", []), *refs_cfg.get("context", [])]
    preds = all_predictions(spec, task, ml, refs)
    rows = labelled(frame, task).filter(pl.col("partition") == "validation")
    kind = task.kind
    metrics = []
    for m in sorted(preds["model"].unique().to_list()):
        if m.endswith("_q90") or m.startswith("Q0"):
            continue
        j = rows.join(preds.filter(pl.col("model") == m).select("sample_id", "value"), on="sample_id").drop_nulls(["y", "value"])
        if j.height:
            y, v = j["y"].to_numpy(), j["value"].to_numpy()
            metrics.append({"task": task.name, "partition": "validation", "model": m, "rows": j.height,
                            "loss": float(loss_rows(kind, y, v).mean())})
    sel = choice["selected"]
    j = paired(preds, rows, sel, refs_cfg["primary"], kind)
    d = daily_diff(j)
    ref_loss = float(j["lb"].mean())
    lo, hi = stationary_bootstrap_mean(d, float(ev["bootstrap"]["mean_block_length"]), int(ev["bootstrap"]["draws"]),
                                       int(ev["bootstrap"]["seed"]))
    prec = INF.precision_rule(lo, hi, ref_loss, float(ev["equivalence_margin"]))
    return {"selected": sel, "primary_reference": refs_cfg["primary"], "validation_metrics": metrics,
            "validation_primary_comparison": {"rows": j.height, "dates": int(d.size), "loss_model": float(j["la"].mean()),
                                              "loss_reference": ref_loss, "boot_ci95_lo": lo, "boot_ci95_hi": hi,
                                              "rel_improvement": float(d.mean()) / ref_loss if ref_loss else None},
            "precision_rule": prec}


def regime_cutpoints(spec: Spec, feats: pl.DataFrame) -> dict[str, Any]:
    view = load_view(spec.build_dir, TASKS["RANGE_CONT"], spec.split_cfg, reveal_test=False)
    daily = RG.daily_regime_variable(view.select("forecast_origin_session", "partition", "range_log_mean_20"))
    return RG.freeze_cutpoints(daily)


# ----------------------------------------------------------------------------- evaluation
def q90_comparison(preds: pl.DataFrame, test: pl.DataFrame, sel: str, boot: dict[str, Any]) -> dict[str, Any] | None:
    """Pre-registered secondary: ML q90 vs Q0 (pinball 0.9, DM and bootstrap), coverage, mean width q90 - q50."""
    qn = ml_q90_model(preds["model"].unique().to_list())
    if not qn:
        return None
    jq = paired(preds, test, qn, "Q0_trailing252_q90", "pinball90")
    q90 = {"model": qn, "reference": "Q0_trailing252_q90", **compare(jq, boot, None, None),
           "coverage_model": IV.coverage(jq["y"].to_numpy(), jq["va"].to_numpy()),
           "coverage_reference": IV.coverage(jq["y"].to_numpy(), jq["vb"].to_numpy())}
    q50 = preds.filter(pl.col("model") == sel).select("sample_id", pl.col("value").alias("q50"))
    w = jq.join(q50, on="sample_id")
    q90["mean_width_q90_minus_q50"] = float((w["va"] - w["q50"]).mean()) if w.height else None
    return q90


def evaluate_task(spec: Spec, task: Task, frame: pl.DataFrame, ml: pl.DataFrame, freeze: dict[str, Any],
                  cut: dict[str, Any]) -> dict[str, Any]:
    ev = spec.cfg["evaluation"]
    refs_cfg = spec.cfg["references"][task.name]
    refs = [refs_cfg["primary"], *refs_cfg.get("co", []), *refs_cfg.get("context", [])]
    preds = all_predictions(spec, task, ml, refs)
    rows_all = labelled(frame, task)
    test = rows_all.filter(pl.col("partition") == "test")
    kind = task.kind
    tf = freeze["tasks"][task.name]
    sel = tf["selected"]
    attainable = bool(tf["precision_rule"]["equivalence_attainable"])
    delta = float(ev["equivalence_margin"])
    boot = ev["bootstrap"]
    # metrics per model on its own forecast rows
    metrics = []
    for m in sorted(preds["model"].unique().to_list()):
        j = test.join(preds.filter(pl.col("model") == m).select("sample_id", "value"), on="sample_id").drop_nulls(["y", "value"])
        n_elig = test.height
        r: dict[str, Any] = {"task": task.name, "partition": "test", "model": m, "eligible": n_elig, "forecasts": j.height}
        if j.height:
            y, v = j["y"].to_numpy(), j["value"].to_numpy()
            if m.endswith("_q90") or m.startswith("Q0"):
                r.update({"pinball_q90": IV.pinball(y, v, 0.9), "coverage_q90": IV.coverage(y, v)})
            elif kind == "continuous":
                r.update({"mae": M.mae(y, v), "rmse": M.rmse(y, v), "pinball_q50": IV.pinball(y, v, 0.5)})
            else:
                r.update({"brier": M.brier(y, v), "log_loss": M.log_loss(y, v), "pr_auc": M.average_precision(y, v),
                          "roc_auc": M.roc_auc(y, v), "prevalence": float(y.mean())})
        metrics.append(r)
    primary = compare(paired(preds, test, sel, refs_cfg["primary"], kind), boot, delta, attainable)
    secondary = []
    for other in [*refs_cfg.get("co", []), *refs_cfg.get("context", [])]:
        secondary.append({"model": sel, "reference": other, **compare(paired(preds, test, sel, other, kind), boot, None, None)})
    for cand in freeze["selection"][task.name]["candidates"]:
        if cand != sel:
            secondary.append({"model": cand, "reference": refs_cfg["primary"],
                              **compare(paired(preds, test, cand, refs_cfg["primary"], kind), boot, None, None)})
    q90 = q90_comparison(preds, test, sel, boot) if kind == "continuous" else None
    # slices of the primary pair: regime and year
    jp = paired(preds, test, sel, refs_cfg["primary"], kind)
    daily = RG.daily_regime_variable(rows_all.select("forecast_origin_session", "partition",
                                                     pl.col("_regime_input").alias("range_log_mean_20")))
    lab = RG.label_regimes(daily, cut).select("forecast_origin_session", "regime")
    jp = jp.join(lab, on="forecast_origin_session", how="left").with_columns(year=pl.col("target_session").dt.year())
    slices = []
    for key in ("regime", "year"):
        for (val,), g in jp.group_by([key], maintain_order=True):
            slices.append({"task": task.name, "slice": key, "value": str(val), "rows": g.height,
                           "loss_model": float(g["la"].mean()), "loss_reference": float(g["lb"].mean()),
                           "rel_improvement": 1 - float(g["la"].mean()) / float(g["lb"].mean()) if g["lb"].mean() else None})
    per_sec = (jp.group_by("security_id").agg(lm=pl.col("la").mean(), lr=pl.col("lb").mean(), n=pl.len())
               .with_columns(model_better=pl.col("lm") < pl.col("lr")))
    macro = {"securities": per_sec.height, "share_model_better": float(per_sec["model_better"].mean()) if per_sec.height else None,
             "macro_loss_model": float(per_sec["lm"].mean()) if per_sec.height else None,
             "macro_loss_reference": float(per_sec["lr"].mean()) if per_sec.height else None}
    return {"task": task.name, "selected": sel, "primary_reference": refs_cfg["primary"], "metrics": metrics,
            "primary": primary, "secondary": secondary, "q90": q90, "slices": sorted(slices, key=lambda s: (s["slice"], s["value"])),
            "per_security": macro}


def apply_holm(results: dict[str, dict[str, Any]], alpha: float) -> None:
    h = INF.holm({t: r["primary"]["dm_p_two_sided"] for t, r in results.items()}, alpha)
    for t, r in results.items():
        p = r["primary"]
        p["p_holm"] = h[t]["p_holm"]
        p["holm_reject"] = h[t]["reject"]
        eq = p.get("tost_equivalent") if p.get("equivalence_attainable") else None
        p["verdict"] = INF.verdict(h[t]["p_holm"], p["mean_daily_diff_ref_minus_model"] or 0.0, alpha, eq)


def manifest_base(spec: Spec, stage: str, git: dict[str, Any], code: str) -> dict[str, Any]:
    return {"stage": stage, "evidence_status": spec.evidence, "source_revision": git, "code_version": code,
            "config_sha256": spec.cfg_sha256, "split_sha256": spec.split_sha256,
            "phase3_lineage_sha256": json.loads((spec.build_dir / "lineage.json").read_text(encoding="utf-8"))["content_sha256"],
            "preregistration": spec.preregistration,
            "dependencies": {"python": platform.python_version(), "polars": pl.__version__, "numpy": np.__version__,
                             "lightgbm": getattr(G.lgb, "__version__", None)}}
