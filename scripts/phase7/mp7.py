"""MarketPulse Phase 7 CLI (reliability and robustness, PHASE_7_SPECIFICATION v1).

Exit codes: 0 ok · 2 config error · 3 BLOCKED (entry gates / test lock) · 4 check failed.

  precheck [--json PATH]   gates P7-G1..G6
  freeze                   static calibrators (Platt, isotonic) and split-conformal offsets fitted on the calibration
                           partition; diagnostics on calibration (in-sample) and validation (backcast)
  evaluate                 H5 (static vs online), H4 (regime contrast), reliability, intervals, shift analysis;
                           only after the logged joint unlock (D-052)
  fixture [--out DIR]      the whole pipeline on the SYNTHETIC fixture (on top of a Phase 6 fixture run)
All commands accept --dry-run.
"""

from __future__ import annotations

import argparse
import copy
import importlib.util
import json
import sys
import time
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

import polars as pl  # noqa: E402

from marketpulse.baselines.gates import decision_status  # noqa: E402
from marketpulse.core.config import ConfigError, load_config  # noqa: E402
from marketpulse.core.logging import event, get_logger  # noqa: E402
from marketpulse.lineage.manifest import code_version, logical_hash  # noqa: E402
from marketpulse.ml import phase5 as P5  # noqa: E402
from marketpulse.ml import phase6 as P6  # noqa: E402
from marketpulse.ml import phase7 as P7  # noqa: E402
from marketpulse.ml.tasks import TASKS  # noqa: E402
from marketpulse.ml.testlock import (TestLockError, git_state, is_committed_unchanged, read_log,  # noqa: E402
                                     require_logged_unlock, sha256_file)

EXIT_OK, EXIT_CONFIG, EXIT_BLOCKED, EXIT_CHECK = 0, 2, 3, 4
CFG = "configs/ml/phase7_v1.yaml"
LOG = get_logger("marketpulse.phase7")
EVIDENCE_REAL = "REAL - FNSPID Track R universe v2, non-commercial research (see docs/PHASE_7_GATE_DECISION.md)"


def _cli(rel: str, name: str) -> Any:
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / rel)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


class Ctx:
    def __init__(self, cfg7: dict[str, Any], cfg7_sha: str, spec5: P5.Spec, p5_reports: Path, p5_preds: Path,
                 p6_reports: Path, p6_preds: Path, reports: Path, news_path: Path, evidence: str, prereg: str | None) -> None:
        self.cfg7, self.cfg7_sha, self.spec5 = cfg7, cfg7_sha, spec5
        self.p5_reports, self.p5_preds, self.p6_reports, self.p6_preds = p5_reports, p5_preds, p6_reports, p6_preds
        self.reports, self.news_path, self.evidence, self.prereg = reports, news_path, evidence, prereg


def real_ctx() -> Ctx:
    cfg = load_config(CFG)
    c = cfg.data
    spec5 = _cli("phase5/mp5.py", "mp5_for_mp7").real_spec("mp7")
    news = load_config(c["phase6"]["config"]).data["news_features"]
    return Ctx(c, cfg.sha256, spec5, ROOT / c["phase5"]["reports"], ROOT / c["phase5"]["predictions"],
               ROOT / c["phase6"]["reports"], ROOT / c["phase6"]["predictions"], ROOT / c["outputs"]["reports"],
               ROOT / news, EVIDENCE_REAL, c["unlock"]["preregistration"])


def _rel(p: Path) -> str:
    return str(p.relative_to(ROOT)).replace("\\", "/") if p.is_relative_to(ROOT) else str(p)


def predictions_match(ctx: Ctx) -> tuple[bool, str]:
    bad = []
    for phase, rep, pdir in (("5", ctx.p5_reports, ctx.p5_preds), ("6", ctx.p6_reports, ctx.p6_preds)):
        frz = rep / "freeze.json"
        if not frz.is_file():
            return False, f"Phase {phase} freeze missing"
        hashes = json.loads(frz.read_text(encoding="utf-8"))["prediction_hashes"]
        for t in TASKS:
            path = pdir / f"{t}.parquet"
            if not path.is_file() or logical_hash(pl.read_parquet(path)) != hashes.get(f"predictions/{t}"):
                bad.append(f"phase{phase}/{t}")
    return not bad, ("all identical to the frozen hashes" if not bad else "differs or missing: " + ", ".join(bad))


def check_all(ctx: Ctx) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []

    def add(gid: str, req: str, ok: bool, ev: str) -> None:
        out.append({"id": gid, "requirement": req, "status": "PASS" if ok else "FAIL", "evidence": ev, "critical": True})

    frz = [ctx.p5_reports / "freeze.json", ctx.p6_reports / "freeze.json"]
    add("P7-G1", "Phase 5 and Phase 6 frozen and committed",
        all(f.is_file() and is_committed_unchanged(ROOT, _rel(f)) for f in frz), ", ".join(_rel(f) for f in frz))
    log = (ROOT / "docs" / "decisions" / "DECISION_LOG.md").read_text(encoding="utf-8")
    sts = {d: (decision_status(log, d) or "absent") for d in ("D-027", "D-028", "D-052")}
    add("P7-G2", "Regime (D-027), calibration protocol (D-028) and joint unlock (D-052) recorded",
        all(v.startswith("ACCEPTED") for v in sts.values()), json.dumps({k: v[:30] for k, v in sts.items()}))
    st = git_state(ROOT)
    add("P7-G3", "Clean source revision", st["dirty"] is False, f"HEAD {st['revision']} dirty={st['dirty']}")
    ok, ev = predictions_match(ctx)
    add("P7-G4", "Phase 5 and Phase 6 predictions identical to their frozen hashes", ok, ev)
    pre = ctx.prereg or ""
    add("P7-G5", "Pre-registration committed", (ROOT / pre).is_file() and is_committed_unchanged(ROOT, pre), pre)
    unlocked = (ROOT / pre).is_file() and any(e.get("preregistration_sha256") == sha256_file(ROOT / pre) for e in read_log(ROOT))
    add("P7-G6", "Test window untouched for this pre-registration", not unlocked, "unlock logged" if unlocked else "no unlock entry")
    return out


def _frame(ctx: Ctx, t: str, feats: pl.DataFrame, reveal: bool) -> pl.DataFrame:
    task = TASKS[t]
    return P5.D.prepare(P5.load_view(ctx.spec5.build_dir, task, ctx.spec5.split_cfg, reveal_test=reveal), feats, task)


def _selected(ctx: Ctx) -> dict[str, str]:
    sel = json.loads((ctx.p5_reports / "freeze.json").read_text(encoding="utf-8"))["selection"]
    return {t: v["selected"] for t, v in sel.items()}


def run_freeze(ctx: Ctx) -> dict[str, Any]:
    git, code = git_state(ROOT), code_version()
    sel = _selected(ctx)
    feats = P5.market_feature_table(ctx.spec5)
    events: dict[str, Any] = {}
    intervals: dict[str, Any] = {}
    for t in P7.EVENT_TASKS:
        models = {"phase5_primary": (pl.read_parquet(ctx.p5_preds / f"{t}.parquet"), sel[t]),
                  "phase6_C": (pl.read_parquet(ctx.p6_preds / f"{t}.parquet"), "C_market_news")}
        events[t] = P7.freeze_event_task(TASKS[t], _frame(ctx, t, feats, False), models, ctx.cfg7, ctx.spec5.split_cfg)
        event(LOG, "task_done", stage="freeze", task=t)
    for t in P7.INTERVAL_TASKS:
        intervals[t] = P7.freeze_interval_task(TASKS[t], _frame(ctx, t, feats, False), pl.read_parquet(ctx.p5_preds / f"{t}.parquet"),
                                               sel[t], P5.q0_predictions(ctx.spec5, TASKS[t]), ctx.cfg7, ctx.spec5.split_cfg)
        event(LOG, "task_done", stage="freeze", task=t)
    p5f, p6f = ctx.p5_reports / "freeze.json", ctx.p6_reports / "freeze.json"
    p5 = json.loads(p5f.read_text(encoding="utf-8"))
    p6 = json.loads(p6f.read_text(encoding="utf-8")) if p6f.is_file() else {}
    diag_e = [d for v in events.values() for f in v.values() for d in f["diagnostics"]]
    diag_i = [d for f in intervals.values() for d in f["diagnostics"]]
    hashes = {"diagnostics_events": P5._csv(pl.DataFrame(diag_e, infer_schema_length=None), ctx.reports / "freeze_diagnostics_events.csv"),
              "diagnostics_intervals": P5._csv(pl.DataFrame(diag_i, infer_schema_length=None), ctx.reports / "freeze_diagnostics_intervals.csv")}
    freeze = {"phase": "7", "frozen_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "source_revision": git,
              "code_version": code, "config_sha256": ctx.cfg7_sha, "preregistration": ctx.prereg,
              "preregistration_sha256": sha256_file(ROOT / ctx.prereg) if ctx.prereg and (ROOT / ctx.prereg).is_file() else None,
              "phase5_freeze_sha256": sha256_file(p5f), "phase6_freeze_sha256": sha256_file(p6f) if p6f.is_file() else None,
              "prediction_hashes": {"phase5": p5["prediction_hashes"], "phase6": p6.get("prediction_hashes")},
              "selected": sel, "calibrators": events, "conformal": intervals,
              "online": {"platt": ctx.cfg7["calibration"]["online"], "aci": ctx.cfg7["intervals"]["online"]},
              "regime_cutpoints": p5["regime_cutpoints"], "summary": P7.freeze_summary(events, intervals),
              "output_hashes": hashes, "evidence_status": ctx.evidence}
    P5._json(ctx.reports / "freeze.json", freeze)
    return {"conformal_offsets": {t: v["offset"] for t, v in intervals.items()},
            "platt": {t: {k: [round(f["platt"]["a"], 4), round(f["platt"]["b"], 4)] for k, f in v.items()} for t, v in events.items()}}


def run_evaluate(ctx: Ctx, unlock: dict[str, Any] | None) -> dict[str, Any]:
    git, code = git_state(ROOT), code_version()
    frz = json.loads((ctx.reports / "freeze.json").read_text(encoding="utf-8"))
    for phase, pdir in (("phase5", ctx.p5_preds), ("phase6", ctx.p6_preds)):
        for t in TASKS:
            if (frz["prediction_hashes"].get(phase) or {}).get(f"predictions/{t}") not in (None, logical_hash(pl.read_parquet(pdir / f"{t}.parquet"))):
                raise RuntimeError(f"{phase}/{t}: predictions differ from the hashes frozen in Phase 7")
    cut, sel, cfg = frz["regime_cutpoints"], frz["selected"], ctx.cfg7
    feats = P5.market_feature_table(ctx.spec5)
    news = P6.news_frame(ctx.news_path) if ctx.news_path.is_file() else None
    ev_res: dict[str, Any] = {}
    iv_res: dict[str, Any] = {}
    small: dict[str, Any] = {}
    drift_err, cusums, feat_drift, news_drift = [], [], None, None
    for t in TASKS:
        task = TASKS[t]
        frame = _frame(ctx, t, feats, True)
        p5p = pl.read_parquet(ctx.p5_preds / f"{t}.parquet")
        if t in P7.EVENT_TASKS:
            models = {"phase5_primary": (p5p, sel[t]), "phase6_C": (pl.read_parquet(ctx.p6_preds / f"{t}.parquet"), "C_market_news")}
            ev_res[t] = P7.evaluate_event_task(task, frame, models, frz["calibrators"][t], cfg, cut)
        else:
            iv_res[t] = P7.evaluate_interval_task(task, frame, p5p, frz["conformal"][t], P5.q0_predictions(ctx.spec5, task), cfg, cut)
        ref = ctx.spec5.cfg["references"][t]["primary"]
        d, c = P7.error_drift_and_cusum(task, frame, p5p, sel[t], P5.reference_predictions(ctx.spec5, task, [ref]), ref, cfg)
        drift_err += d
        cusums.append(c)
        if t == "RANGE_CONT":
            feat_drift = P7.feature_drift(frame, P5.D.market_columns(feats), cfg, int(cfg["evaluation"]["bootstrap"]["seed"]))
            if news is not None:
                news_drift = P7.news_coverage_drift(frame, news)
        small[t] = (task, frame.select("sample_id", "target_session", "partition", str(task.label)))
        event(LOG, "task_done", stage="evaluate", task=t)
        del frame, p5p
    alpha = float(cfg["evaluation"]["holm_alpha"])
    h5 = [r["H5"] for r in [*ev_res.values(), *iv_res.values()] if r["H5"]]
    h4 = [h for r in ev_res.values() for h in (r["H4"] or [])]
    P7.apply_family(h5, alpha, "online better", "static better", "no difference detected")
    P7.apply_family(h4, alpha, "higher in the high-volatility regime", "lower in the high-volatility regime",
                    "no regime difference detected")
    tgt_drift = P7.target_drift(small)
    out = ctx.reports / "test"

    def df(rows: list[dict[str, Any]]) -> pl.DataFrame:
        return pl.DataFrame(rows, infer_schema_length=None) if rows else pl.DataFrame({"empty": []})

    fam = [{"family": "H5", **{k: v for k, v in r.items() if not isinstance(v, (list, dict))}} for r in h5] + \
          [{"family": "H4", **{k: v for k, v in r.items() if not isinstance(v, (list, dict))}} for r in h4]
    hashes = {
        "primary": P5._csv(df(fam), out / "primary_H4_H5.csv"),
        "calibration_metrics": P5._csv(df([m for r in ev_res.values() for m in r["metrics"]]), out / "calibration_metrics.csv"),
        "reliability": P5._csv(df([m for r in ev_res.values() for m in r["reliability"]]), out / "reliability.csv"),
        "slices_events": P5._csv(df([m for r in ev_res.values() for m in r["slices"]]), out / "slices_events.csv"),
        "calibration_drift": P5._csv(df([m for r in ev_res.values() for m in r["calibration_drift"]]), out / "calibration_drift.csv"),
        "interval_metrics": P5._csv(df([m for r in iv_res.values() for m in r["metrics"]]), out / "interval_metrics.csv"),
        "slices_intervals": P5._csv(df([m for r in iv_res.values() for m in r["slices"]]), out / "slices_intervals.csv"),
        "error_drift": P5._csv(df(drift_err), out / "error_drift.csv"),
        "target_drift": P5._csv(tgt_drift if tgt_drift.height else df([]), out / "target_drift.csv"),
    }
    if feat_drift is not None and feat_drift.height:
        hashes["feature_drift"] = P5._csv(feat_drift, out / "feature_drift.csv")
        top = (feat_drift.filter(pl.col("partition") == "test").group_by("feature")
               .agg(mean_psi=pl.col("psi").mean(), max_psi=pl.col("psi").max(), mean_w1_scaled=pl.col("w1_scaled").mean())
               .sort("mean_psi", descending=True))
        hashes["feature_drift_top"] = P5._csv(top, out / "feature_drift_top.csv")
    if news_drift is not None:
        hashes["news_coverage_drift"] = P5._csv(news_drift, out / "news_coverage_drift.csv")
    results = {"unlock": unlock, "H5": h5, "H4": h4, "cusum": cusums,
               "online_platt_refits": {t: r["online_refits"] for t, r in ev_res.items()},
               "aci": {t: r["aci_log"] for t, r in iv_res.items()}, "pinball_dm": {t: r["pinball_dm"] for t, r in iv_res.items()},
               "caveat": "Conformal guarantees assume exchangeability; under temporal dependence ACI gives only long-run "
                         "average coverage bounds (research plan §8)."}
    hashes["results"] = P5._json(out / "test_results.json", results)
    P5._json(out / "evaluate_manifest.json", {"stage": "evaluate", "evidence_status": ctx.evidence, "source_revision": git,
                                              "code_version": code, "unlock": unlock, "output_hashes": hashes,
                                              "freeze_sha256": sha256_file(ctx.reports / "freeze.json")})
    return {"H5": {r["id"]: r["verdict"] for r in h5}, "H4": {r["id"]: r["verdict"] for r in h4}}


def fixture_ctx(out: Path) -> Ctx:
    mp6 = _cli("phase6/mp6.py", "mp6_for_mp7")
    p6_dir = out / "phase6"
    if not (p6_dir / "reports" / "freeze.json").is_file():
        mp6.run_fixture(p6_dir)
    c6 = mp6.fixture_ctx(p6_dir)
    cfg7 = copy.deepcopy(load_config(CFG).data)
    cfg7["calibration"]["partition"] = "validation"       # the synthetic split has no calibration partition
    return Ctx(cfg7, "fixture", c6.spec5, c6.p5_reports, c6.p5_preds, c6.reports, c6.data_out / "predictions",
               out / "reports", c6.news_path, P5.EVIDENCE_SYNTHETIC, None)


def run_fixture(out: Path) -> dict[str, Any]:
    ctx = fixture_ctx(out)
    frz = run_freeze(ctx)
    ev = run_evaluate(ctx, {"synthetic": True})
    return {"evidence_status": ctx.evidence, "freeze": frz, "evaluate": ev}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="mp7", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="command", required=True)
    for name in ("precheck", "freeze", "evaluate", "fixture"):
        s = sub.add_parser(name)
        s.add_argument("--dry-run", action="store_true")
        if name == "precheck":
            s.add_argument("--json")
        if name == "fixture":
            s.add_argument("--out", default=str(ROOT / "data" / "processed" / "phase7_fixture"))
    a = ap.parse_args(argv)
    try:
        if a.command == "fixture":
            out = Path(a.out)
            if ROOT / "reports" in out.resolve().parents:
                print("synthetic outputs may not be written under reports/", file=sys.stderr)
                return EXIT_CONFIG
            if a.dry_run:
                print(json.dumps({"would_run": "fixture", "out": str(out)}))
                return EXIT_OK
            print(json.dumps(run_fixture(out), indent=1, default=str))
            return EXIT_OK
        ctx = real_ctx()
        checks = check_all(ctx)
        status = "READY" if all(c["status"] == "PASS" or (a.command == "evaluate" and c["id"] == "P7-G6") for c in checks) else "BLOCKED"
        if a.command == "precheck":
            res = {"status": status, "checks": checks}
            if a.json and not a.dry_run:
                Path(a.json).parent.mkdir(parents=True, exist_ok=True)
                Path(a.json).write_text(json.dumps(res, indent=1) + "\n", encoding="utf-8")
            print(json.dumps(res, indent=1))
            return EXIT_OK if status == "READY" else EXIT_BLOCKED
        if status != "READY":
            print(json.dumps({"status": "BLOCKED", "failing": [c for c in checks if c["status"] != "PASS"]}, indent=1))
            return EXIT_BLOCKED
        if a.dry_run:
            print(json.dumps({"would_run": a.command}))
            return EXIT_OK
        if a.command == "freeze":
            res2 = run_freeze(ctx)
        else:
            try:
                entry = require_logged_unlock(ROOT, ctx.prereg or "")
            except TestLockError as exc:
                print(json.dumps({"status": "BLOCKED", "error": str(exc)}), file=sys.stderr)
                return EXIT_BLOCKED
            res2 = run_evaluate(ctx, entry)
        print(json.dumps({"status": "DONE", **res2}, indent=1, default=str))
        return EXIT_OK
    except ConfigError as exc:
        print(json.dumps({"status": "CONFIG_ERROR", "error": str(exc)}), file=sys.stderr)
        return EXIT_CONFIG


if __name__ == "__main__":
    sys.exit(main())
