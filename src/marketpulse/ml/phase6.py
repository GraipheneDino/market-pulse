"""Phase 6 runner: does news add predictive value? (PHASE_6_SPECIFICATION v1)

Configurations per task, all with the Phase 5 primary model's family and hyperparameters, fitted on
the train partition and evaluated on the identical row set (the market-only view):
  A  market only        = the Phase 5 primary model (its frozen predictions; a refit checks determinism)
  B  news + calendar    = N1 news features + issue-agnostic calendar features, no price history
  C  market + news      = A's features + N1 news features
News ladder: N1 activity (Phase 3 `date_only_lagged` features). N2 sentiment is infeasible in this
environment (D-023, D-050), so N3 does not apply. Primary family P1-P4 = C vs A on test.
"""

from __future__ import annotations

from typing import Any

import numpy as np
import polars as pl

from marketpulse.baselines import metrics as M
from marketpulse.baselines.compare import stationary_bootstrap_mean
from marketpulse.evaluation import inference as INF
from marketpulse.evaluation import regimes as RG
from marketpulse.lineage.manifest import logical_hash
from marketpulse.ml import folds as FO
from marketpulse.ml import gbm as G
from marketpulse.ml import phase5 as P5
from marketpulse.ml import search as SE
from marketpulse.ml.tasks import Task

PREFIX = "news_dlag"
WINDOWS = (1, 5, 20)
P_IDS = {"RANGE_CONT": "P1", "GAP_CONT": "P2", "RANGE_EVENT": "P3", "GAP_EVENT": "P4"}


def n1_names() -> list[str]:
    cols = [f"{PREFIX}_{k}_{w}" for k in ("count", "dupgroups", "publishers") for w in WINDOWS]
    return cols + [f"{PREFIX}_hours_since_last_20", f"{PREFIX}_activity_ratio_20", "news_has_1", "news_has_5"]


def news_frame(path: Any) -> pl.DataFrame:
    """sample_id + N1 features. Counts are null (not 0) where coverage is missing (Phase 3 rule)."""
    nf = pl.read_parquet(path)
    base = [f"{PREFIX}_{k}_{w}" for k in ("count", "dupgroups", "publishers") for w in WINDOWS]
    extra = [f"{PREFIX}_hours_since_last_20", f"{PREFIX}_activity_ratio_20"]
    return nf.select("sample_id", *[pl.col(c).cast(pl.Float64) for c in base + extra],
                     news_has_1=(pl.col(f"{PREFIX}_dupgroups_1") > 0).cast(pl.Float64),
                     news_has_5=(pl.col(f"{PREFIX}_dupgroups_5") > 0).cast(pl.Float64))


def config_label(sel: str) -> tuple[str, str]:
    model, fs = sel.split("_", 1)
    return model, fs


def fit_config(spec5: P5.Spec, td: P5.TaskData, fs: str, model: str, cand: dict[str, Any], info5: dict[str, Any]
               ) -> np.ndarray:
    """Fit one configuration on the train partition with the Phase 5 primary model's hyperparameters."""
    kind = td.task.kind
    ok = np.isfinite(td.y)
    tr = FO.final_fit_mask(td.partition) & ok
    if model == "M1":
        lam = float(cand["config_id"].split("=")[1])
        eps_q = float(spec5.cfg["models"]["M1"]["continuous"].get("eps_quantile", 0.01))
        pred, _ = P5.fit_predict_m1(kind, td.X[fs][tr], td.y[tr], td.X[fs], lam, eps_q)
        return pred
    m2 = spec5.cfg["models"]["M2"]
    fixed = dict(m2.get("fixed", {}))
    c = info5["config"]
    rounds = int(info5["rounds"])
    params = G.params_for(kind, SE.strip_id(c), fixed, int(spec5.cfg["seed"]), int(spec5.cfg["threads"]))
    r = G.train(params, G.dataset(td.X[fs][tr], td.y[tr], int(fixed.get("max_bin", 255))), None, rounds, None, kind)
    return G.predict(r, td.X[fs], num_iteration=rounds)


def post(kind: str, p: np.ndarray) -> np.ndarray:
    return np.maximum(p, 0.0) if kind == "continuous" else np.clip(p, 1e-9, 1 - 1e-9)


def fit_task(spec5: P5.Spec, td: P5.TaskData, sel: str, cand: dict[str, Any], info5: dict[str, Any],
             p5_pred: pl.DataFrame, evidence: str) -> tuple[pl.DataFrame, dict[str, Any]]:
    model, fs = config_label(sel)
    kind = td.task.kind
    a_refit = post(kind, fit_config(spec5, td, fs, model, cand, info5))
    a_frozen = (td.frame.select("sample_id").join(p5_pred.filter(pl.col("model") == sel).select("sample_id", "value"),
                                                  on="sample_id", how="left")["value"].to_numpy())
    preds = {"A_market": a_frozen,
             "C_market_news": post(kind, fit_config(spec5, td, f"{fs}+N", model, cand, info5)),
             "B_news_calendar": post(kind, fit_config(spec5, td, "NEWS_ONLY", model, cand, info5))}
    info = {"phase5_model": sel, "family": model, "feature_set_A": fs, "n_features": {k: len(v) for k, v in td.names.items()},
            "A_refit_identical_to_phase5": bool(np.array_equal(a_refit, a_frozen)),
            "A_refit_max_abs_diff": float(np.nanmax(np.abs(a_refit - a_frozen))),
            "row_index_sha256": logical_hash(td.frame.select("sample_id"))}
    base = td.frame.select(*P5.PRED_COLS)
    out = pl.concat([base.with_columns(model=pl.lit(k), value=pl.Series(v, dtype=pl.Float64)) for k, v in sorted(preds.items())])
    return out.with_columns(task=pl.lit(td.task.name), evidence_status=pl.lit(evidence)).sort("model", "sample_id"), info


def loss_kind(task: Task) -> str:
    return "pinball50" if task.kind == "continuous" else "event"


def freeze_task(spec5: P5.Spec, task: Task, frame: pl.DataFrame, preds: pl.DataFrame, cfg6: dict[str, Any]) -> dict[str, Any]:
    ev = cfg6["evaluation"]
    rows = P5.labelled(frame, task).filter(pl.col("partition") == "validation")
    out: dict[str, Any] = {}
    for m in ("C_market_news", "B_news_calendar"):
        j = P5.paired(preds, rows, m, "A_market", loss_kind(task))
        d = P5.daily_diff(j)
        ref = float(j["lb"].mean())
        lo, hi = stationary_bootstrap_mean(d, float(ev["bootstrap"]["mean_block_length"]), int(ev["bootstrap"]["draws"]),
                                           int(ev["bootstrap"]["seed"]))
        out[m] = {"rows": j.height, "dates": int(d.size), "loss_model": float(j["la"].mean()), "loss_A": ref,
                  "rel_improvement_vs_A": float(d.mean()) / ref if ref else None, "boot_ci95_lo": lo, "boot_ci95_hi": hi}
        if m == "C_market_news":
            out["precision_rule"] = INF.precision_rule(lo, hi, ref, float(ev["equivalence_margin"]))
    return out


def evaluate_task(spec5: P5.Spec, task: Task, frame: pl.DataFrame, preds: pl.DataFrame, freeze: dict[str, Any],
                  cfg6: dict[str, Any], cut: dict[str, Any], news: pl.DataFrame) -> dict[str, Any]:
    ev = cfg6["evaluation"]
    boot = ev["bootstrap"]
    rows_all = P5.labelled(frame, task)
    test = rows_all.filter(pl.col("partition") == "test")
    lk = loss_kind(task)
    attainable = bool(freeze["tasks"][task.name]["precision_rule"]["equivalence_attainable"])
    primary = P5.compare(P5.paired(preds, test, "C_market_news", "A_market", lk), boot, float(ev["equivalence_margin"]), attainable)
    secondary = [{"comparison": "B_vs_A", **P5.compare(P5.paired(preds, test, "B_news_calendar", "A_market", lk), boot, None, None)}]
    news_days = test.join(news.filter(pl.col("news_has_1") == 1.0).select("sample_id"), on="sample_id")
    secondary.append({"comparison": "C_vs_A_news_days_only",
                      **P5.compare(P5.paired(preds, news_days, "C_market_news", "A_market", lk), boot, None, None)})
    metrics = []
    val = rows_all.filter(pl.col("partition") == "validation")
    for m in ("A_market", "B_news_calendar", "C_market_news"):
        pm = preds.filter(pl.col("model") == m).select("sample_id", "value")
        j = test.join(pm, on="sample_id").drop_nulls(["y", "value"])
        y, v = j["y"].to_numpy(), j["value"].to_numpy()
        r: dict[str, Any] = {"task": task.name, "model": m, "rows": j.height}
        if not j.height:
            metrics.append(r)
            continue
        if task.kind == "continuous":
            r.update({"pinball_q50": float(np.mean(0.5 * np.abs(y - v))), "mae": M.mae(y, v), "rmse": M.rmse(y, v)})
        else:
            r.update({"brier": M.brier(y, v), "log_loss": M.log_loss(y, v), "pr_auc": M.average_precision(y, v),
                      "roc_auc": M.roc_auc(y, v), "prevalence": float(y.mean())})
            # operating threshold (research plan §7 secondary): max-F1 on validation, as in Phase 4; applied to test
            jv = val.join(pm, on="sample_id").drop_nulls(["y", "value"])
            t_op = M.select_threshold_max_f1(jv["y"].to_numpy(), jv["value"].to_numpy()) if jv.height else None
            if t_op is not None:
                r.update({f"op_{k}": x for k, x in M.thresholded(y, v, t_op).items()})
        metrics.append(r)
    jp = P5.paired(preds, test, "C_market_news", "A_market", lk)
    daily = RG.daily_regime_variable(rows_all.select("forecast_origin_session", "partition",
                                                     pl.col("_regime_input").alias("range_log_mean_20")))
    lab = RG.label_regimes(daily, cut).select("forecast_origin_session", "regime")
    jp = jp.join(lab, on="forecast_origin_session", how="left").with_columns(year=pl.col("target_session").dt.year())
    slices = []
    for key in ("regime", "year"):
        for (val,), g in jp.group_by([key], maintain_order=True):
            slices.append({"task": task.name, "slice": key, "value": str(val), "rows": g.height,
                           "loss_C": float(g["la"].mean()), "loss_A": float(g["lb"].mean()),
                           "rel_improvement_C_vs_A": 1 - float(g["la"].mean()) / float(g["lb"].mean()) if g["lb"].mean() else None})
    share_news = float(test.join(news.select("sample_id", "news_has_1"), on="sample_id", how="left")["news_has_1"].mean() or 0.0)
    return {"task": task.name, "p_id": P_IDS[task.name], "primary": primary, "secondary": secondary, "metrics": metrics,
            "slices": sorted(slices, key=lambda s: (s["slice"], s["value"])), "test_share_rows_with_news_day": share_news,
            "_daily": jp.group_by("target_session", maintain_order=True).agg(d=(pl.col("lb") - pl.col("la")).mean(),
                                                                             ref=pl.col("lb").mean()).sort("target_session")}


def h3_contrast(res: dict[str, dict[str, Any]], boot: dict[str, Any]) -> dict[str, Any]:
    """H3 (descriptive): relative effect of news on range (P1) minus on gap (P2), bootstrap CI over dates."""
    r, g = res["RANGE_CONT"]["_daily"], res["GAP_CONT"]["_daily"]
    j = r.join(g, on="target_session", suffix="_g").sort("target_session")
    rel_r = j["d"].to_numpy() / float(r["ref"].mean())
    rel_g = j["d_g"].to_numpy() / float(g["ref"].mean())
    diff = rel_r - rel_g
    lo, hi = stationary_bootstrap_mean(diff, float(boot["mean_block_length"]), int(boot["draws"]), int(boot["seed"]))
    return {"dates": int(diff.size), "rel_effect_range": float(rel_r.mean()), "rel_effect_gap": float(rel_g.mean()),
            "difference": float(diff.mean()), "boot_ci95_lo": lo, "boot_ci95_hi": hi}
