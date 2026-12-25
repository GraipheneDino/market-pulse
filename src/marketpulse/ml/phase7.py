"""Phase 7 runner: reliability and robustness (PHASE_7_SPECIFICATION v1).

freeze   (no test labels) static calibrators fitted on the calibration partition (D-028): Platt (primary) and
         isotonic (secondary) for the Phase 5 primary event models and the Phase 6 C models; a split-conformal
         offset for each Phase 5 q90 model. Diagnostics on the calibration partition (in-sample for the
         calibrators) and on validation (out-of-sample backcast).
evaluate (after the logged joint unlock, D-052)
         H5  static vs online: static Platt vs online Platt (events, Brier, DM-HAC); split-conformal q90 vs
             ACI (absolute coverage error, stationary bootstrap). Holm over the four.
         H4  calibration slope and intercept in the high-volatility regime minus the other regimes (D-027),
             stationary bootstrap over dates. Holm over the four.
         Reliability tables, interval coverage and width per regime and year, and the shift analysis of
         research plan §10 (feature, target, error, calibration and news-coverage drift; CUSUM).
"""

from __future__ import annotations

import math
from dataclasses import asdict
from datetime import date
from typing import Any

import numpy as np
import polars as pl

from marketpulse.baselines import metrics as M
from marketpulse.evaluation import calibration as CB
from marketpulse.evaluation import inference as INF
from marketpulse.evaluation import intervals as IV
from marketpulse.evaluation import regimes as RG
from marketpulse.evaluation import shift as SH
from marketpulse.ml import phase5 as P5
from marketpulse.ml.tasks import Task

EVENT_TASKS = ("RANGE_EVENT", "GAP_EVENT")
INTERVAL_TASKS = ("RANGE_CONT", "GAP_CONT")


# ----------------------------------------------------------------------------- statistics helpers
def stationary_indices(n: int, mean_block: float, draws: int, seed: int) -> np.ndarray:
    """draws x n date indices from the Politis-Romano stationary bootstrap (circular)."""
    rng = np.random.default_rng(seed)
    idx = np.empty((draws, n), dtype=np.int64)
    idx[:, 0] = rng.integers(n, size=draws)
    restart = rng.random((draws, n)) < 1.0 / mean_block
    starts = rng.integers(n, size=(draws, n))
    for i in range(1, n):
        idx[:, i] = np.where(restart[:, i], starts[:, i], (idx[:, i - 1] + 1) % n)
    return idx


def date_weights(idx: np.ndarray, n: int) -> np.ndarray:
    """How often each date appears in each bootstrap replicate (draws x n)."""
    return np.stack([np.bincount(row, minlength=n) for row in idx]).astype(float)


def boot_p(stats: np.ndarray) -> float:
    """Two-sided percentile-bootstrap p-value for H0: statistic = 0 (consistent with the percentile CI)."""
    s = stats[np.isfinite(stats)]
    return float(min(1.0, 2.0 * min((s <= 0).mean(), (s >= 0).mean()))) if s.size else float("nan")


def weighted_logistic(x: np.ndarray, y: np.ndarray, w: np.ndarray, iters: int = 60, tol: float = 1e-10
                      ) -> tuple[float, float]:
    """y ~ a + b x with row weights, Newton-Raphson from (0, 1) (calibrated scores sit near the identity)."""
    if x.size == 0 or w.sum() <= 0:
        return float("nan"), float("nan")
    a, b = 0.0, 1.0
    for _ in range(iters):
        p = 1.0 / (1.0 + np.exp(-(a + b * x)))
        r, s = w * (y - p), w * p * (1.0 - p)
        sx = s * x
        g = np.array([r.sum(), (r * x).sum()])
        h = np.array([[s.sum(), sx.sum()], [sx.sum(), (sx * x).sum()]]) + 1e-9 * np.eye(2)
        step = np.linalg.solve(h, g)
        a, b = a + float(step[0]), b + float(step[1])
        if float(np.max(np.abs(step))) < tol:
            break
    return a, b


def conformal_offset(scores: np.ndarray, alpha: float) -> tuple[float, float]:
    """Split-conformal upper offset: the k-th smallest score y - q90 with k = ceil((n + 1)(1 - alpha)), capped at n.
    Returns (offset, k / n)."""
    s = np.asarray(scores, dtype=float)
    s = s[np.isfinite(s)]
    n = s.size
    if n == 0:
        return 0.0, float("nan")
    k = min(math.ceil((n + 1) * (1 - alpha) - 1e-9), n)
    return float(np.partition(s, k - 1)[k - 1]), k / n


def prob_diag(p: np.ndarray, y: np.ndarray, bins: int = 10, bins2: int = 15) -> dict[str, Any]:
    si = CB.calibration_slope_intercept(p, y)
    bd = CB.brier_decomposition(p, y, bins)
    return {"rows": int(y.size), "events": int(y.sum()), "prevalence": float(y.mean()), "mean_p": float(p.mean()),
            "brier": float(np.mean((p - y) ** 2)), "log_loss": M.log_loss(y, p), f"ece_{bins}": CB.ece(p, y, bins),
            f"ece_{bins2}": CB.ece(p, y, bins2), "slope": si["slope"], "intercept": si["intercept"],
            "intercept_slope_fixed_1": si["intercept_slope_fixed_1"],
            "brier_reliability": bd["reliability"], "brier_resolution": bd["resolution"], "brier_uncertainty": bd["uncertainty"]}


def q_diag(y: np.ndarray, bound: np.ndarray, q50: np.ndarray, alpha: float) -> dict[str, Any]:
    cov = IV.coverage(y, bound)
    return {"rows": int(y.size), "coverage": cov, "abs_coverage_error": abs(cov - (1 - alpha)),
            "mean_width_vs_q50": float(np.mean(bound - q50)), "pinball_q90": IV.pinball(y, bound, 1 - alpha)}


# ----------------------------------------------------------------------------- data assembly
def with_preds(rows: pl.DataFrame, preds: pl.DataFrame, cols: dict[str, str]) -> pl.DataFrame:
    out = rows
    for col, model in cols.items():
        out = out.join(preds.filter(pl.col("model") == model).select("sample_id", pl.col("value").alias(col)),
                       on="sample_id", how="left")
    return out


def regime_labels(rows_all: pl.DataFrame, cut: dict[str, Any]) -> pl.DataFrame:
    daily = RG.daily_regime_variable(rows_all.select("forecast_origin_session", "partition",
                                                     pl.col("_regime_input").alias("range_log_mean_20")))
    return RG.label_regimes(daily, cut).select("forecast_origin_session", "regime")


def _d(x: pl.Series) -> np.ndarray:
    return x.to_numpy().astype("datetime64[D]")


def fit_bounds(split_cfg: dict[str, Any], partition: str) -> tuple[np.datetime64, np.datetime64]:
    b = split_cfg["boundaries"][partition]
    return np.datetime64(str(b["start"])), np.datetime64(str(b["end"]))


def slices(df: pl.DataFrame, cols: dict[str, str], kind: str, alpha: float = 0.1) -> list[dict[str, Any]]:
    """Per regime and per target year: metrics for each method column (kind 'event' or 'interval')."""
    out = []
    df = df.with_columns(year=pl.col("target_session").dt.year().cast(pl.Utf8))
    for key in ("regime", "year"):
        for (val,), g in df.group_by([key], maintain_order=True):
            y = g["y"].to_numpy()
            for method, col in cols.items():
                v = g[col].to_numpy()
                ok = np.isfinite(v)
                if not ok.any():
                    continue
                row: dict[str, Any] = {"slice": key, "value": str(val), "method": method, "rows": int(ok.sum())}
                if kind == "event":
                    si = CB.calibration_slope_intercept(v[ok], y[ok])
                    row.update({"brier": float(np.mean((v[ok] - y[ok]) ** 2)), "ece_10": CB.ece(v[ok], y[ok], 10),
                                "slope": si["slope"], "intercept": si["intercept"], "prevalence": float(y[ok].mean())})
                else:
                    row.update(q_diag(y[ok], v[ok], g["q50"].to_numpy()[ok], alpha))
                out.append(row)
    return sorted(out, key=lambda r: (r["slice"], r["value"], r["method"]))


def rolling_windows(sessions: np.ndarray, size: int, step: int) -> list[tuple[np.datetime64, np.datetime64]]:
    """(first, last) session of windows of `size` distinct sessions, ending every `step` sessions."""
    u = np.unique(sessions)
    return [(u[max(0, e - size + 1)], u[e]) for e in range(size - 1, u.size, step)] if u.size >= size else \
        ([(u[0], u[-1])] if u.size else [])


# ----------------------------------------------------------------------------- freeze
def freeze_event_task(task: Task, frame: pl.DataFrame, models: dict[str, tuple[pl.DataFrame, str]],
                      cfg: dict[str, Any], split_cfg: dict[str, Any]) -> dict[str, Any]:
    c = cfg["calibration"]
    part = c["partition"]
    bins, bins2 = int(c["diagnostics"]["bins"]), int(c["diagnostics"]["bins_sensitivity"])
    lo, hi = fit_bounds(split_cfg, part)
    rows_all = P5.labelled(frame, task)
    out: dict[str, Any] = {}
    for label, (preds, model) in models.items():
        r = with_preds(rows_all, preds, {"p": model}).drop_nulls(["y", "p"])
        cal = r.filter(pl.col("partition") == part)
        tgt = _d(cal["target_session"])
        CB.assert_fit_window(tgt, lo, hi, f"{task.name} {label} calibrator")
        first, last = CB.first_last(tgt)
        p, y = cal["p"].to_numpy(), cal["y"].to_numpy()
        platt, iso = CB.fit_platt(p, y, first, last), CB.fit_isotonic(p, y, first, last)
        diags = []
        for pname, sub in ((f"{part} (in-sample for the calibrators)", cal),
                           ("validation (out-of-sample backcast)", r.filter(pl.col("partition") == "validation"))):
            pp, yy = sub["p"].to_numpy(), sub["y"].to_numpy()
            if not yy.size:
                continue
            for method, q in (("uncalibrated", pp), ("platt", CB.apply_platt(platt, pp)), ("isotonic", CB.apply_isotonic(iso, pp))):
                diags.append({"task": task.name, "model": label, "partition": pname, "method": method,
                              **prob_diag(q, yy, bins, bins2)})
        out[label] = {"model": model, "platt": platt.as_dict(), "isotonic": asdict(iso), "n_calibration_rows": int(y.size),
                      "calibration_events": int(y.sum()), "events_at_least_200": bool(y.sum() >= 200), "diagnostics": diags}
    return out


def freeze_interval_task(task: Task, frame: pl.DataFrame, preds: pl.DataFrame, q50_model: str, q0: pl.DataFrame,
                         cfg: dict[str, Any], split_cfg: dict[str, Any]) -> dict[str, Any]:
    part = cfg["calibration"]["partition"]
    alpha = float(cfg["intervals"]["alpha"])
    lo, hi = fit_bounds(split_cfg, part)
    q90_model = next(m for m in sorted(preds["model"].unique().to_list()) if m.endswith("_q90"))
    r = (with_preds(P5.labelled(frame, task), preds, {"q90": q90_model, "q50": q50_model})
         .join(q0.select("sample_id", pl.col("value").alias("q0")), on="sample_id", how="left").drop_nulls(["y", "q90", "q50"]))
    cal = r.filter(pl.col("partition") == part)
    tgt = _d(cal["target_session"])
    CB.assert_fit_window(tgt, lo, hi, f"{task.name} conformal offset")
    first, last = CB.first_last(tgt)
    offset, level = conformal_offset((cal["y"] - cal["q90"]).to_numpy(), alpha)
    diags = []
    for pname, sub in ((f"{part} (in-sample for the offset)", cal),
                       ("validation (out-of-sample backcast)", r.filter(pl.col("partition") == "validation"))):
        if not sub.height:
            continue
        y, q90, q50 = sub["y"].to_numpy(), sub["q90"].to_numpy(), sub["q50"].to_numpy()
        for method, b in (("q90_raw", q90), ("conformal_static", q90 + offset)):
            diags.append({"task": task.name, "partition": pname, "method": method, **q_diag(y, b, q50, alpha)})
        s0 = sub.drop_nulls("q0")
        if s0.height:
            diags.append({"task": task.name, "partition": pname, "method": "Q0_trailing252",
                          **q_diag(s0["y"].to_numpy(), s0["q0"].to_numpy(), s0["q50"].to_numpy(), alpha)})
    return {"q90_model": q90_model, "q50_model": q50_model, "alpha": alpha, "offset": offset, "level": level,
            "n_calibration_rows": cal.height, "fit_first": first, "fit_last": last, "diagnostics": diags}


def freeze_summary(events: dict[str, Any], intervals: dict[str, Any]) -> list[dict[str, Any]]:
    """Compact validation-backcast table for reports and the monitor."""
    rows = []
    for t, v in events.items():
        for label, f in v.items():
            for d in f["diagnostics"]:
                if d["partition"].startswith("validation"):
                    rows.append({"task": t, "model": label, "method": d["method"], "metric": "brier / ece_10 / slope",
                                 "value": f"{d['brier']:.5f} / {d['ece_10']:.4f} / {d['slope']:.3f}"})
    for t, f in intervals.items():
        for d in f["diagnostics"]:
            if d["partition"].startswith("validation"):
                rows.append({"task": t, "model": f["q90_model"], "method": d["method"], "metric": "coverage / width",
                             "value": f"{d['coverage']:.4f} / {d['mean_width_vs_q50']:.5f}"})
    return rows


# ----------------------------------------------------------------------------- evaluate: events
def h4_contrast(test: pl.DataFrame, pcol: str, boot: dict[str, Any]) -> list[dict[str, Any]]:
    """Calibration slope and intercept (y ~ a + b logit p) in the high regime minus the other regimes."""
    t = test.drop_nulls(["regime", pcol]).sort("target_session")
    high = (t["regime"] == "high").to_numpy()
    base = {"rows_high": int(high.sum()), "rows_other": int((~high).sum())}
    if not high.any() or high.all():
        return [{"statistic": f"{s}_high_minus_other", "estimate": None, "boot_ci95_lo": None, "boot_ci95_hi": None,
                 "p_boot": float("nan"), "note": "one regime group is empty", **base} for s in ("slope", "intercept")]
    dates, didx = np.unique(_d(t["target_session"]), return_inverse=True)
    x, y = CB.logit(t[pcol].to_numpy()), t["y"].to_numpy()

    def stat(w: np.ndarray) -> tuple[float, float, tuple[float, float, float, float]]:
        ah, bh = weighted_logistic(x[high], y[high], w[high])
        ao, bo = weighted_logistic(x[~high], y[~high], w[~high])
        return bh - bo, ah - ao, (ah, bh, ao, bo)

    s_obs, i_obs, (ah, bh, ao, bo) = stat(np.ones(y.size))
    idx = stationary_indices(dates.size, float(boot["mean_block_length"]), int(boot["draws"]), int(boot["seed"]))
    W = date_weights(idx, dates.size)
    bs = np.array([stat(W[d][didx])[:2] for d in range(W.shape[0])])
    out = []
    for k, name, obs in ((0, "slope", s_obs), (1, "intercept", i_obs)):
        lo, hi = np.nanpercentile(bs[:, k], [2.5, 97.5])
        out.append({"statistic": f"{name}_high_minus_other", "estimate": obs, "boot_ci95_lo": float(lo), "boot_ci95_hi": float(hi),
                    "p_boot": boot_p(bs[:, k]), "high_slope": bh, "high_intercept": ah, "other_slope": bo,
                    "other_intercept": ao, "dates": int(dates.size), **base})
    return out


def rolling_calibration(test: pl.DataFrame, cols: dict[str, str], size: int, step: int) -> list[dict[str, Any]]:
    out = []
    for first, last in rolling_windows(_d(test["target_session"]), size, step):
        g = test.filter(pl.col("target_session").is_between(first.item(), last.item()))
        y = g["y"].to_numpy()
        for method, col in cols.items():
            si = CB.calibration_slope_intercept(g[col].to_numpy(), y)
            out.append({"window_first": str(first), "window_last": str(last), "method": method, "rows": int(y.size),
                        "slope": si["slope"], "intercept": si["intercept"], "brier": float(np.mean((g[col].to_numpy() - y) ** 2))})
    return out


def evaluate_event_task(task: Task, frame: pl.DataFrame, models: dict[str, tuple[pl.DataFrame, str]], frz: dict[str, Any],
                        cfg: dict[str, Any], cut: dict[str, Any]) -> dict[str, Any]:
    c, ev = cfg["calibration"], cfg["evaluation"]
    rows_all = P5.labelled(frame, task)
    reg = regime_labels(rows_all, cut)
    res: dict[str, Any] = {"task": task.name, "metrics": [], "slices": [], "reliability": [], "calibration_drift": [],
                           "H5": None, "H4": None, "online_refits": None}
    for label, (preds, model) in models.items():
        f = frz[label]
        platt, iso = CB.PlattFit(**f["platt"]), CB.IsotonicFit(**f["isotonic"])
        r = with_preds(rows_all, preds, {"p": model}).drop_nulls(["p"])
        cal = r.filter(pl.col("partition") == c["partition"]).drop_nulls("y")
        test = (r.filter(pl.col("partition") == "test").drop_nulls("y").sort("target_session", "sample_id")
                .join(reg, on="forecast_origin_session", how="left"))
        if not test.height:
            continue
        p, y = test["p"].to_numpy(), test["y"].to_numpy()
        on = c["online"]
        p_on, log = CB.online_platt(p, y, _d(test["forecast_origin_session"]), _d(test["target_session"]),
                                    cal["p"].to_numpy(), cal["y"].to_numpy(), int(on["refit_every_origins"]), on.get("window_rows"))
        methods = {"uncalibrated": p, "platt_static": CB.apply_platt(platt, p), "isotonic_static": CB.apply_isotonic(iso, p),
                   "platt_online": p_on}
        test = test.with_columns(**{f"p_{k}": pl.Series(v, dtype=pl.Float64) for k, v in methods.items()})
        bins = int(c["diagnostics"]["bins"])
        for k, v in methods.items():
            res["metrics"].append({"task": task.name, "model": label, "method": k,
                                   **prob_diag(v, y, bins, int(c["diagnostics"]["bins_sensitivity"]))})
            res["reliability"] += [{"task": task.name, "model": label, "method": k, **b} for b in CB.equal_mass_bins(v, y, bins)]
        res["slices"] += [{"task": task.name, "model": label, **s} for s in slices(test, {k: f"p_{k}" for k in methods}, "event")]
        if label != "phase5_primary":
            continue
        j = test.select("target_session", "sample_id", "y", la=(pl.col("p_platt_online") - pl.col("y")) ** 2,
                        lb=(pl.col("p_platt_static") - pl.col("y")) ** 2)
        res["H5"] = {"id": f"H5_{task.name}", "comparison": "platt_online vs platt_static (Brier)",
                     "statistic": "mean_t(L_static - L_online); positive = online better",
                     **P5.compare(j, ev["bootstrap"], None, None)}
        res["H5"]["p_family"] = res["H5"]["dm_p_two_sided"]
        res["H5"]["diff"] = res["H5"]["mean_daily_diff_ref_minus_model"]
        res["H4"] = [{"id": f"H4_{task.name}_{h['statistic'].split('_')[0]}", "task": task.name, "probabilities": "platt_static", **h}
                     for h in h4_contrast(test, "p_platt_static", ev["bootstrap"])]
        res["calibration_drift"] = [{"task": task.name, **d} for d in rolling_calibration(
            test, {"uncalibrated": "p_uncalibrated", "platt_static": "p_platt_static"},
            int(cfg["shift"]["windows"]["sessions"]), int(cfg["shift"]["windows"]["step"]))]
        res["online_refits"] = log
    return res


# ----------------------------------------------------------------------------- evaluate: intervals
def evaluate_interval_task(task: Task, frame: pl.DataFrame, preds: pl.DataFrame, frz: dict[str, Any], q0: pl.DataFrame,
                           cfg: dict[str, Any], cut: dict[str, Any]) -> dict[str, Any]:
    iv, ev, part = cfg["intervals"], cfg["evaluation"], cfg["calibration"]["partition"]
    alpha = float(frz["alpha"])
    rows_all = P5.labelled(frame, task)
    r = (with_preds(rows_all, preds, {"q90": frz["q90_model"], "q50": frz["q50_model"]})
         .join(q0.select("sample_id", pl.col("value").alias("q0")), on="sample_id", how="left"))
    cal = r.filter(pl.col("partition") == part).drop_nulls(["y", "q90"])
    test = (r.filter(pl.col("partition") == "test").drop_nulls(["y", "q90", "q50"]).sort("target_session", "sample_id")
            .join(regime_labels(rows_all, cut), on="forecast_origin_session", how="left"))
    res: dict[str, Any] = {"task": task.name, "metrics": [], "slices": [], "H5": None, "aci_log": None, "pinball_dm": None}
    if not test.height:
        return res
    y, q90, q50 = test["y"].to_numpy(), test["q90"].to_numpy(), test["q50"].to_numpy()
    on = iv["online"]
    aci, log = IV.aci_upper(q90, y, _d(test["forecast_origin_session"]), _d(test["target_session"]),
                            (cal["y"] - cal["q90"]).to_numpy(), _d(cal["target_session"]), alpha, float(on["gamma"]),
                            int(on["window_sessions"]))
    test = test.with_columns(b_q90_raw=pl.Series(q90), b_conformal_static=pl.Series(q90 + float(frz["offset"])),
                             b_aci_online=pl.Series(aci), b_Q0_trailing252=pl.col("q0"))
    cols = {"q90_raw": "b_q90_raw", "conformal_static": "b_conformal_static", "aci_online": "b_aci_online",
            "Q0_trailing252": "b_Q0_trailing252"}
    for k, col in cols.items():
        g = test.drop_nulls(col)
        res["metrics"].append({"task": task.name, "method": k, **q_diag(g["y"].to_numpy(), g[col].to_numpy(), g["q50"].to_numpy(), alpha)})
    res["slices"] = [{"task": task.name, **s} for s in slices(test, cols, "interval", alpha)]
    # H5 (intervals): |coverage - (1 - alpha)| static conformal minus ACI, stationary bootstrap over dates
    dates, didx = np.unique(_d(test["target_session"]), return_inverse=True)
    n_t = np.bincount(didx, minlength=dates.size).astype(float)
    cs = np.bincount(didx, weights=(y <= test["b_conformal_static"].to_numpy()).astype(float), minlength=dates.size)
    ca = np.bincount(didx, weights=(y <= aci).astype(float), minlength=dates.size)
    target_cov = 1 - alpha

    def stat(nn: np.ndarray, s: np.ndarray, a: np.ndarray) -> np.ndarray:
        return np.abs(s / nn - target_cov) - np.abs(a / nn - target_cov)

    obs = float(stat(n_t.sum(keepdims=True), cs.sum(keepdims=True), ca.sum(keepdims=True))[0])
    W = date_weights(stationary_indices(dates.size, float(ev["bootstrap"]["mean_block_length"]), int(ev["bootstrap"]["draws"]),
                                        int(ev["bootstrap"]["seed"])), dates.size)
    bs = stat(W @ n_t, W @ cs, W @ ca)
    lo, hi = np.nanpercentile(bs, [2.5, 97.5])
    res["H5"] = {"id": f"H5_{task.name}_q90", "comparison": "aci_online vs conformal_static (absolute coverage error)",
                 "statistic": "|cov_static - 0.9| - |cov_aci - 0.9|; positive = online better", "rows": int(y.size),
                 "dates": int(dates.size), "coverage_static": float(cs.sum() / n_t.sum()), "coverage_aci": float(ca.sum() / n_t.sum()),
                 "diff": obs, "boot_ci95_lo": float(lo), "boot_ci95_hi": float(hi), "p_family": boot_p(bs)}
    jq = test.select("target_session", "sample_id", "y",
                     la=pl.max_horizontal(0.9 * (pl.col("y") - pl.col("b_aci_online")), -0.1 * (pl.col("y") - pl.col("b_aci_online"))),
                     lb=pl.max_horizontal(0.9 * (pl.col("y") - pl.col("b_conformal_static")),
                                          -0.1 * (pl.col("y") - pl.col("b_conformal_static"))))
    res["pinball_dm"] = {"comparison": "aci_online vs conformal_static (pinball 0.9), secondary", **P5.compare(jq, ev["bootstrap"], None, None)}
    res["aci_log"] = log[:: max(1, len(log) // 50)]
    return res


def apply_family(rows: list[dict[str, Any]], alpha: float, positive: str, negative: str, null: str) -> None:
    """Holm over a family; verdicts from the sign of `diff` (or `estimate`) and the adjusted p-value."""
    h = INF.holm({r["id"]: float(r.get("p_family", r.get("p_boot", float("nan")))) for r in rows}, alpha)
    for r in rows:
        r["p_holm"], r["holm_reject"] = h[r["id"]]["p_holm"], h[r["id"]]["reject"]
        d = r.get("diff", r.get("estimate"))
        r["verdict"] = (positive if (d or 0) > 0 else negative) if r["holm_reject"] and d is not None else null


# ----------------------------------------------------------------------------- shift analysis (descriptive)
def feature_drift(frame: pl.DataFrame, names: list[str], cfg: dict[str, Any], seed: int) -> pl.DataFrame:
    sh = cfg["shift"]
    ref_all = frame.filter(pl.col("partition") == "train")
    ref = ref_all.sample(min(int(sh["reference_rows"]), ref_all.height), seed=seed) if ref_all.height else ref_all
    post = frame.filter(pl.col("partition") != "train").sort("target_session")
    rows = []
    for first, last in rolling_windows(_d(post["target_session"]), int(sh["windows"]["sessions"]), int(sh["windows"]["step"])):
        g = post.filter(pl.col("target_session").is_between(first.item(), last.item()))
        part = g["partition"][-1] if g.height else None
        for n in names:
            r, cvals = ref[n].cast(pl.Float64).to_numpy(), g[n].cast(pl.Float64).to_numpy()
            sd = float(np.nanstd(r)) if r.size else float("nan")
            rows.append({"feature": n, "window_first": str(first), "window_last": str(last), "partition": part,
                         "psi": SH.psi(r, cvals, int(sh["psi_bins"])),
                         "w1_scaled": SH.wasserstein_1d(r, cvals) / sd if sd and math.isfinite(sd) else float("nan")})
    return pl.DataFrame(rows, infer_schema_length=None)


def target_drift(frames: dict[str, tuple[Task, pl.DataFrame]]) -> pl.DataFrame:
    """Monthly mean, median and q90 of each target (for events the mean is the event prevalence), all partitions."""
    parts = []
    for t, (task, f) in frames.items():
        lab = str(task.label)
        if lab not in f.columns:
            continue
        g = (f.drop_nulls(lab).with_columns(month=pl.col("target_session").dt.strftime("%Y-%m"))
             .group_by("month").agg(rows=pl.len(), mean=pl.col(lab).cast(pl.Float64).mean(),
                                    q50=pl.col(lab).cast(pl.Float64).quantile(0.5), q90=pl.col(lab).cast(pl.Float64).quantile(0.9),
                                    partition=pl.col("partition").last())
             .with_columns(task=pl.lit(t), label=pl.lit(lab)))
        parts.append(g)
    return pl.concat(parts, how="vertical_relaxed").sort("task", "month") if parts else pl.DataFrame()


def error_drift_and_cusum(task: Task, frame: pl.DataFrame, ml: pl.DataFrame, sel: str, refp: pl.DataFrame, ref: str,
                          cfg: dict[str, Any]) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Rolling mean loss of the Phase 5 primary model vs its reference; CUSUM on the standardised daily differential
    (standardised with the validation-period mean and SD, monitored over the calibration and test periods)."""
    preds = pl.concat([ml.select("sample_id", "model", "value"), refp.select("sample_id", "model", "value")], how="vertical_relaxed")
    rows = P5.labelled(frame, task).filter(pl.col("partition") != "train")
    j = P5.paired(preds, rows, sel, ref, task.kind)
    daily = (j.group_by("target_session", maintain_order=True)
             .agg(loss_model=pl.col("la").mean(), loss_ref=pl.col("lb").mean(), d=(pl.col("lb") - pl.col("la")).mean(),
                  partition=pl.col("partition").first()).sort("target_session"))
    size = int(cfg["shift"]["windows"]["sessions"])
    daily = daily.with_columns(roll_model=pl.col("loss_model").rolling_mean(size), roll_ref=pl.col("loss_ref").rolling_mean(size))
    drift = (daily.with_columns(month=pl.col("target_session").dt.strftime("%Y-%m")).group_by("month", maintain_order=True)
             .agg(pl.col("target_session").last(), pl.col("roll_model").last(), pl.col("roll_ref").last(), pl.col("partition").last())
             .with_columns(task=pl.lit(task.name), model=pl.lit(sel), reference=pl.lit(ref)).drop_nulls("roll_model"))
    val = daily.filter(pl.col("partition") == "validation")["d"].to_numpy()
    mon = daily.filter(pl.col("partition").is_in(["calibration", "test"]))
    z = SH.standardise(mon["d"].to_numpy(), float(np.mean(val)) if val.size else 0.0, float(np.std(val, ddof=1)) if val.size > 1 else 0.0)
    cs = SH.cusum(z, float(cfg["shift"]["cusum"]["k"]), float(cfg["shift"]["cusum"]["h"]))
    dates = mon["target_session"].to_list()
    cs["alarms"] = [{**a, "date": str(dates[a["index"]])} for a in cs["alarms"]]
    return drift.to_dicts(), {"task": task.name, "model": sel, "reference": ref, "series": "d_t = L_ref - L_model",
                              "standardised_on": "validation", "monitored": "calibration + test", **cs}


def news_coverage_drift(frame: pl.DataFrame, news: pl.DataFrame) -> pl.DataFrame:
    j = frame.select("sample_id", "target_session").join(news, on="sample_id", how="left")
    return (j.with_columns(month=pl.col("target_session").dt.strftime("%Y-%m")).group_by("month")
            .agg(rows=pl.len(), coverage_observed_share=pl.col("news_dlag_count_1").is_not_null().mean(),
                 mean_articles_1=pl.col("news_dlag_count_1").mean(), mean_publishers_1=pl.col("news_dlag_publishers_1").mean(),
                 news_day_share=pl.col("news_has_1").mean())
            .sort("month"))


def iso_date(x: Any) -> date:
    return x if isinstance(x, date) else date.fromisoformat(str(x))
