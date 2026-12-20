"""MarketPulse Phase 6 CLI (news value: configurations A / B / C, PHASE_6_SPECIFICATION v1).

Exit codes: 0 ok · 2 config error · 3 BLOCKED (entry gates / test lock) · 4 check failed.

  precheck [--json PATH]   gates P6-G1..G6
  fit                      A (Phase 5 primary, frozen + determinism refit), B and C on train
  freeze                   validation-only C vs A and B vs A, D-046 precision rule, hashes
  evaluate                 P1-P4 (C vs A on test) + H3 + secondary; only after the logged unlock
  fixture [--out DIR]      the whole pipeline on the SYNTHETIC fixture (on top of a Phase 5 fixture run)
All commands accept --dry-run.
"""

from __future__ import annotations

import argparse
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
from marketpulse.ml.tasks import TASKS  # noqa: E402
from marketpulse.ml.testlock import (TestLockError, git_state, is_committed_unchanged, read_log,  # noqa: E402
                                     require_logged_unlock, sha256_file)

EXIT_OK, EXIT_CONFIG, EXIT_BLOCKED, EXIT_CHECK = 0, 2, 3, 4
CFG = "configs/ml/phase6_v1.yaml"
LOG = get_logger("marketpulse.phase6")
EVIDENCE_REAL = "REAL - FNSPID Track R universe v2, date-only lagged news (CONDITIONAL), non-commercial research"


def _mp5() -> Any:
    spec = importlib.util.spec_from_file_location("mp5_for_mp6", ROOT / "scripts" / "phase5" / "mp5.py")
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    sys.modules["mp5_for_mp6"] = mod
    spec.loader.exec_module(mod)
    return mod


class Ctx:
    def __init__(self, cfg6: dict[str, Any], cfg6_sha: str, spec5: P5.Spec, p5_reports: Path, p5_preds: Path,
                 reports: Path, data_out: Path, news_path: Path, evidence: str, prereg: str | None) -> None:
        self.cfg6, self.cfg6_sha, self.spec5 = cfg6, cfg6_sha, spec5
        self.p5_reports, self.p5_preds, self.reports, self.data_out = p5_reports, p5_preds, reports, data_out
        self.news_path, self.evidence, self.prereg = news_path, evidence, prereg


def real_ctx() -> Ctx:
    cfg = load_config(CFG)
    spec5 = _mp5().real_spec("mp6")
    c = cfg.data
    return Ctx(c, cfg.sha256, spec5, ROOT / c["phase5"]["reports"], ROOT / c["phase5"]["predictions"],
               ROOT / c["outputs"]["reports"], ROOT / c["outputs"]["data"], ROOT / c["news_features"], EVIDENCE_REAL,
               c["unlock"]["preregistration"])


def check_all(ctx: Ctx) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []

    def add(gid: str, req: str, ok: bool, ev: str) -> None:
        out.append({"id": gid, "requirement": req, "status": "PASS" if ok else "FAIL", "evidence": ev, "critical": True})

    frz = ctx.p5_reports / "freeze.json"
    rel = str(frz.relative_to(ROOT)) if frz.is_relative_to(ROOT) else str(frz)
    add("P6-G1", "Phase 5 frozen and committed (selection, final fit, freeze)", frz.is_file() and is_committed_unchanged(ROOT, rel), rel)
    log = (ROOT / "docs" / "decisions" / "DECISION_LOG.md").read_text(encoding="utf-8")
    sts = {d: (decision_status(log, d) or "absent") for d in ("D-023", "D-030", "D-039", "D-050", "D-052")}
    add("P6-G2", "News decisions recorded (D-023 sentiment disposition, D-030 dedup, D-039 date-only lag, D-052 unlock)",
        all(v != "absent" for v in sts.values()), json.dumps({k: v[:30] for k, v in sts.items()}))
    st = git_state(ROOT)
    add("P6-G3", "Clean source revision", st["dirty"] is False, f"HEAD {st['revision']} dirty={st['dirty']}")
    add("P6-G4", "News features present (Phase 3 v2, date_only_lagged)", ctx.news_path.is_file(), str(ctx.news_path))
    pre = ctx.prereg or ""
    add("P6-G5", "Pre-registration committed", (ROOT / pre).is_file() and is_committed_unchanged(ROOT, pre), pre)
    unlocked = (ROOT / pre).is_file() and any(e.get("preregistration_sha256") == sha256_file(ROOT / pre) for e in read_log(ROOT))
    add("P6-G6", "Test window untouched for this pre-registration", not unlocked, "unlock logged" if unlocked else "no unlock entry")
    return out


def _load(ctx: Ctx, t: str, feats: pl.DataFrame, news: pl.DataFrame, reveal: bool) -> P5.TaskData:
    sel = json.loads((ctx.p5_reports / "selection.json").read_text(encoding="utf-8"))[t]["selected"]
    _, fs = P6.config_label(sel)
    return P5.load_task_data(ctx.spec5, TASKS[t], feats, [fs, f"{fs}+N", "NEWS_ONLY"], reveal_test=reveal,
                             extra_frame=news, extra_names=P6.n1_names())


def run_fit(ctx: Ctx) -> dict[str, Any]:
    git, code = git_state(ROOT), code_version()
    chosen = json.loads((ctx.p5_reports / "selection.json").read_text(encoding="utf-8"))
    final = json.loads((ctx.p5_reports / "final_fit.json").read_text(encoding="utf-8"))
    feats = P5.market_feature_table(ctx.spec5)
    news = P6.news_frame(ctx.news_path)
    hashes, info = {}, {}
    for t in ctx.cfg6["tasks"]:
        td = _load(ctx, t, feats, news, False)
        sel = chosen[t]["selected"]
        p5_pred = pl.read_parquet(ctx.p5_preds / f"{t}.parquet")
        preds, inf = P6.fit_task(ctx.spec5, td, sel, chosen[t]["candidates"][sel], final[t]["models"][sel], p5_pred, ctx.evidence)
        path = ctx.data_out / "predictions" / f"{t}.parquet"
        path.parent.mkdir(parents=True, exist_ok=True)
        preds.write_parquet(path)
        hashes[f"predictions/{t}"] = logical_hash(preds)
        info[t] = {**inf, "features": td.names}
        del td, preds
        event(LOG, "task_done", stage="fit", task=t)
    hashes["fit"] = P5._json(ctx.reports / "fit.json", info)
    man = {"stage": "fit", "evidence_status": ctx.evidence, "source_revision": git, "code_version": code,
           "config_sha256": ctx.cfg6_sha, "output_hashes": hashes}
    P5._json(ctx.reports / "fit_manifest.json", man)
    return {"A_refit_identical": {t: v["A_refit_identical_to_phase5"] for t, v in info.items()}}


def run_freeze(ctx: Ctx) -> dict[str, Any]:
    git, code = git_state(ROOT), code_version()
    fit_man = json.loads((ctx.reports / "fit_manifest.json").read_text(encoding="utf-8"))
    feats = P5.market_feature_table(ctx.spec5)
    tasks = {}
    for t in ctx.cfg6["tasks"]:
        task = TASKS[t]
        frame = P5.D.prepare(P5.load_view(ctx.spec5.build_dir, task, ctx.spec5.split_cfg, reveal_test=False), feats, task)
        preds = pl.read_parquet(ctx.data_out / "predictions" / f"{t}.parquet")
        if logical_hash(preds) != fit_man["output_hashes"][f"predictions/{t}"]:
            raise RuntimeError(f"{t}: predictions changed since the fit manifest")
        tasks[t] = P6.freeze_task(ctx.spec5, task, frame, preds, ctx.cfg6)
        event(LOG, "task_done", stage="freeze", task=t)
    p5f = ctx.p5_reports / "freeze.json"
    freeze = {"phase": "6", "frozen_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "source_revision": git,
              "code_version": code, "config_sha256": ctx.cfg6_sha, "preregistration": ctx.prereg,
              "preregistration_sha256": sha256_file(ROOT / ctx.prereg) if ctx.prereg and (ROOT / ctx.prereg).is_file() else None,
              "phase5_freeze_sha256": sha256_file(p5f), "prediction_hashes": fit_man["output_hashes"], "tasks": tasks,
              "evidence_status": ctx.evidence}
    P5._json(ctx.reports / "freeze.json", freeze)
    return {t: {"C_vs_A_validation_rel": v["C_market_news"]["rel_improvement_vs_A"],
                "equivalence_attainable": v["precision_rule"]["equivalence_attainable"]} for t, v in tasks.items()}


def run_evaluate(ctx: Ctx, unlock: dict[str, Any] | None) -> dict[str, Any]:
    git, code = git_state(ROOT), code_version()
    freeze = json.loads((ctx.reports / "freeze.json").read_text(encoding="utf-8"))
    cut = json.loads((ctx.p5_reports / "freeze.json").read_text(encoding="utf-8"))["regime_cutpoints"]
    feats = P5.market_feature_table(ctx.spec5)
    news = P6.news_frame(ctx.news_path)
    res = {}
    for t in ctx.cfg6["tasks"]:
        task = TASKS[t]
        frame = P5.D.prepare(P5.load_view(ctx.spec5.build_dir, task, ctx.spec5.split_cfg, reveal_test=True), feats, task)
        preds = pl.read_parquet(ctx.data_out / "predictions" / f"{t}.parquet")
        if logical_hash(preds) != freeze["prediction_hashes"][f"predictions/{t}"]:
            raise RuntimeError(f"{t}: predictions differ from the frozen hashes")
        res[t] = P6.evaluate_task(ctx.spec5, task, frame, preds, freeze, ctx.cfg6, cut, news)
        event(LOG, "task_done", stage="evaluate", task=t)
    P5.apply_holm(res, float(ctx.cfg6["evaluation"]["holm_alpha"]))
    h3 = P6.h3_contrast(res, ctx.cfg6["evaluation"]["bootstrap"]) if {"RANGE_CONT", "GAP_CONT"} <= set(res) else None
    for r in res.values():
        r.pop("_daily", None)
    out = ctx.reports / "test"
    hashes = {
        "primary": P5._csv(pl.DataFrame([{"p_id": r["p_id"], "task": t, "comparison": "C_market_news vs A_market", **r["primary"]}
                                        for t, r in res.items()], infer_schema_length=None), out / "primary_P1_P4.csv"),
        "secondary": P5._csv(pl.DataFrame([{"task": t, **s} for t, r in res.items() for s in r["secondary"]],
                                         infer_schema_length=None), out / "secondary.csv"),
        "metrics": P5._csv(pl.DataFrame([m for r in res.values() for m in r["metrics"]], infer_schema_length=None), out / "test_metrics.csv"),
        "slices": P5._csv(pl.DataFrame([s for r in res.values() for s in r["slices"]], infer_schema_length=None), out / "slices.csv"),
    }
    hashes["results"] = P5._json(out / "test_results.json", {"unlock": unlock, "results": res, "H3": h3})
    P5._json(out / "evaluate_manifest.json", {"stage": "evaluate", "evidence_status": ctx.evidence, "source_revision": git,
                                              "code_version": code, "unlock": unlock, "output_hashes": hashes,
                                              "freeze_sha256": sha256_file(ctx.reports / "freeze.json")})
    return {t: {"p_id": r["p_id"], "verdict": r["primary"]["verdict"], "rel_improvement": r["primary"]["rel_improvement"],
                "p_holm": r["primary"]["p_holm"]} for t, r in res.items()} | {"H3": h3}


def fixture_ctx(out: Path) -> Ctx:
    mp5 = _mp5()
    p5_dir = out / "phase5"
    if not (p5_dir / "reports" / "freeze.json").is_file():
        mp5.run_fixture(p5_dir)
    spec5 = mp5.fixture_spec(p5_dir)
    cfg6 = json.loads(json.dumps(load_config(CFG).data))
    return Ctx(cfg6, "fixture", spec5, p5_dir / "reports", p5_dir / "data" / "predictions", out / "reports", out / "data",
               spec5.build_dir / "features" / "news_date_only_lagged.parquet", P5.EVIDENCE_SYNTHETIC, None)


def run_fixture(out: Path) -> dict[str, Any]:
    ctx = fixture_ctx(out)
    fit = run_fit(ctx)
    frz = run_freeze(ctx)
    ev = run_evaluate(ctx, {"synthetic": True})
    return {"evidence_status": ctx.evidence, "fit": fit, "freeze": frz, "evaluate": ev}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="mp6", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="command", required=True)
    for name in ("precheck", "fit", "freeze", "evaluate", "fixture"):
        s = sub.add_parser(name)
        s.add_argument("--dry-run", action="store_true")
        if name == "precheck":
            s.add_argument("--json")
        if name == "fixture":
            s.add_argument("--out", default=str(ROOT / "data" / "processed" / "phase6_fixture"))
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
        status = "READY" if all(c["status"] == "PASS" or (a.command == "evaluate" and c["id"] == "P6-G6") for c in checks) else "BLOCKED"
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
        if a.command == "fit":
            res2 = run_fit(ctx)
        elif a.command == "freeze":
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
