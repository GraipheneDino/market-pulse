"""MarketPulse Phase 5 CLI (market-only ML, PHASE_5_SPECIFICATION v1.1).

Exit codes: 0 ok · 2 config error · 3 BLOCKED (entry gates / test lock) · 4 check failed.

  precheck [--json PATH]   evaluate gates P5-G1..G7; exit 3 if any critical gate fails
  select                   rolling-origin selection (real data; requires a READY precheck)
  fit                      final fits on train + predictions for every partition
  freeze                   validation-only comparison, D-046 precision rule, regime cut-points
  evaluate                 test evaluation; refuses unless the unlock is logged
                           (scripts/research/unlock_test.py performs the single joint unlock)
  fixture [--out DIR]      the whole pipeline on the SYNTHETIC fixture (outputs under data/ only)
All commands accept --dry-run.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import tempfile
import time
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

import numpy as np  # noqa: E402
import polars as pl  # noqa: E402

from marketpulse.baselines.gates import decision_status  # noqa: E402
from marketpulse.core.config import ConfigError, load_config  # noqa: E402
from marketpulse.core.logging import event  # noqa: E402
from marketpulse.lineage.manifest import code_version, logical_hash  # noqa: E402
from marketpulse.ml import phase5 as P  # noqa: E402
from marketpulse.ml.tasks import TASKS  # noqa: E402
from marketpulse.ml.testlock import (TestLockError, git_state, is_committed_unchanged, read_log,  # noqa: E402
                                     require_logged_unlock, sha256_file)

EXIT_OK, EXIT_CONFIG, EXIT_BLOCKED, EXIT_CHECK = 0, 2, 3, 4
CFG = "configs/ml/phase5_v1.yaml"
SPEC_DOC = "docs/PHASE_5_SPECIFICATION.md"


def real_spec(command: str) -> P.Spec:
    cfg = load_config(CFG)
    split = load_config(cfg.data["split"])
    return P.Spec(ROOT, cfg.data, cfg.sha256, split.data, split.sha256, ROOT / cfg.data["phase3_build"],
                  ROOT / cfg.data["phase4_predictions"], ROOT / cfg.data["outputs"]["reports"],
                  ROOT / cfg.data["outputs"]["data"], P.EVIDENCE_REAL, cfg.data["unlock"]["preregistration"], command)


# ----------------------------------------------------------------------------- gates
def check_all(spec: P.Spec) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []

    def add(gid: str, req: str, ok: bool | None, evidence: str) -> None:
        out.append({"id": gid, "requirement": req, "status": "PASS" if ok else ("BLOCKED" if ok is None else "FAIL"),
                    "evidence": evidence, "critical": True})

    p4 = ROOT / spec.cfg["phase4_run_manifest"]
    note = ROOT / "docs" / "PHASE_4_V2_GATE_NOTE.md"
    if p4.is_file() and note.is_file():
        m = json.loads(p4.read_text(encoding="utf-8"))
        lin = json.loads((spec.build_dir / "lineage.json").read_text(encoding="utf-8"))["content_sha256"]
        ok = (m["run"]["git"]["dirty"] is False and m["content"]["phase3_dataset"]["content_sha256"] == lin
              and "**CONDITIONAL GO**" in note.read_text(encoding="utf-8"))
        add("P5-G1", "Phase 4 CONDITIONAL GO on universe v2 (clean run on the Phase 5 build)", ok,
            f"{spec.cfg['phase4_run_manifest']}: dirty={m['run']['git']['dirty']}, phase3={m['content']['phase3_dataset']['content_sha256'][:12]}")
    else:
        add("P5-G1", "Phase 4 CONDITIONAL GO on universe v2", None, "missing Phase 4 v2 manifest or gate note")
    log = (ROOT / "docs" / "decisions" / "DECISION_LOG.md").read_text(encoding="utf-8")
    sts = {d: (decision_status(log, d) or "absent") for d in ("D-014v2", "D-046", "D-049")}
    spec_ok = bool(re.search(r"\*\*Status:\*\*\s*ACCEPTED", (ROOT / SPEC_DOC).read_text(encoding="utf-8")))
    add("P5-G2", "Owner decisions recorded (D-014v2, D-046) and the specification ACCEPTED",
        all(sts[d].upper().startswith("ACCEPTED") for d in ("D-014v2", "D-046")) and spec_ok,
        f"D-014v2: {sts['D-014v2'][:40]} | D-046: {sts['D-046'][:40]} | spec ACCEPTED: {spec_ok}")
    st = git_state(ROOT)
    add("P5-G3", "Clean source revision", st["dirty"] is False, f"HEAD {st['revision']} dirty={st['dirty']}")
    try:
        import lightgbm
        lgb_ok, lgb_ev = True, f"lightgbm {lightgbm.__version__} imports from {Path(sys.executable).parent}"
    except Exception as exc:  # noqa: BLE001  (Application Control raises ImportError/OSError variants)
        lgb_ok, lgb_ev = False, repr(exc)
    add("P5-G4", "ML library imports under Application Control, with a decision-log entry",
        lgb_ok and sts["D-049"].upper().startswith("ACCEPTED"), f"{lgb_ev}; D-049: {sts['D-049'][:30]}")
    ok_refs, ev_refs = references_match(spec)
    add("P5-G5", "References = lowest validation primary loss in the Phase 4 v2 run", ok_refs, ev_refs)
    pre = spec.preregistration or ""
    add("P5-G6", "Pre-registration committed", (ROOT / pre).is_file() and is_committed_unchanged(ROOT, pre),
        f"{pre} sha256={sha256_file(ROOT / pre)[:12] if (ROOT / pre).is_file() else None}")
    unlocked = (ROOT / pre).is_file() and any(e.get("preregistration_sha256") == sha256_file(ROOT / pre) for e in read_log(ROOT))
    add("P5-G7", "Test window untouched (no logged unlock for this pre-registration)", not unlocked,
        "no unlock entry" if not unlocked else "an unlock entry exists")
    return out


def references_match(spec: P.Spec) -> tuple[bool, str]:
    d = Path(spec.cfg["phase4_predictions"]).parent
    c = pl.read_csv(ROOT / d / "baseline_metrics_continuous.csv")
    e = pl.read_csv(ROOT / d / "baseline_metrics_events.csv")
    found = {}
    for t in ("RANGE_CONT", "GAP_CONT"):
        found[t] = c.filter((pl.col("task") == t) & (pl.col("partition") == "validation")).sort("mae_pooled")["model"][0]
    for t in ("RANGE_EVENT", "GAP_EVENT"):
        found[t] = (e.filter((pl.col("task") == t) & (pl.col("partition") == "validation") & pl.col("brier").is_not_null())
                    .sort("brier")["model"][0])
    ok = all(found[t] == spec.cfg["references"][t]["primary"] for t in found)
    return ok, json.dumps(found)


def overall(checks: list[dict[str, Any]], allow: tuple[str, ...] = ()) -> str:
    return "READY" if all(c["status"] == "PASS" or c["id"] in allow for c in checks if c["critical"]) else "BLOCKED"


# ----------------------------------------------------------------------------- stages
def run_select(spec: P.Spec) -> dict[str, Any]:
    git, code = git_state(ROOT), code_version()
    t0 = time.time()
    feats = P.market_feature_table(spec)
    sets = sorted(set(spec.cfg["models"]["M1"]["feature_sets"]) | set(spec.cfg["models"]["M2"]["feature_sets"]))
    rows: list[dict[str, Any]] = []
    for t in spec.cfg["tasks"]:
        td = P.load_task_data(spec, TASKS[t], feats, sets)
        rows += P.select_task(spec, td)
        del td
    df = pl.DataFrame(rows)
    summ, chosen = P.summarise_selection(df)
    hashes = {"selection_folds": P._csv(df.with_columns(evidence_status=pl.lit(spec.evidence)), spec.reports / "selection_folds.csv"),
              "selection_summary": P._csv(summ, spec.reports / "selection_summary.csv"),
              "selection": P._json(spec.reports / "selection.json", chosen)}
    man = {**P.manifest_base(spec, "select", git, code), "seconds": round(time.time() - t0, 1),
           "folds": [f.as_dict() for f in P.FO.make_folds(spec.cfg["folds"])], "output_hashes": hashes}
    P._json(spec.reports / "select_manifest.json", man)
    return {"selected": {t: v["selected"] for t, v in chosen.items()}, "seconds": man["seconds"]}


def run_fit(spec: P.Spec) -> dict[str, Any]:
    git, code = git_state(ROOT), code_version()
    t0 = time.time()
    chosen = json.loads((spec.reports / "selection.json").read_text(encoding="utf-8"))
    feats = P.market_feature_table(spec)
    sets = sorted(set(spec.cfg["models"]["M1"]["feature_sets"]) | set(spec.cfg["models"]["M2"]["feature_sets"]))
    info, hashes, imps = {}, {}, []
    for t in spec.cfg["tasks"]:
        td = P.load_task_data(spec, TASKS[t], feats, sets)
        preds, inf, imp = P.fit_task(spec, td, chosen[t])
        path = spec.data_out / "predictions" / f"{t}.parquet"
        path.parent.mkdir(parents=True, exist_ok=True)
        preds.write_parquet(path)
        hashes[f"predictions/{t}"] = logical_hash(preds)
        info[t] = {**inf, "features": {fs: td.names[fs] for fs in td.names}}
        imps += imp
        del td, preds
        event(P.LOG, "task_done", stage="fit", task=t, seconds=round(time.time() - t0, 1))
    hashes["permutation_importance"] = P._csv(pl.DataFrame(imps), spec.reports / "permutation_importance.csv")
    hashes["final_fit"] = P._json(spec.reports / "final_fit.json", info)
    man = {**P.manifest_base(spec, "fit", git, code), "seconds": round(time.time() - t0, 1), "output_hashes": hashes}
    P._json(spec.reports / "fit_manifest.json", man)
    return {"predictions": {k: v for k, v in hashes.items() if k.startswith("predictions/")}, "seconds": man["seconds"]}


def run_freeze(spec: P.Spec) -> dict[str, Any]:
    git, code = git_state(ROOT), code_version()
    chosen = json.loads((spec.reports / "selection.json").read_text(encoding="utf-8"))
    fit_man = json.loads((spec.reports / "fit_manifest.json").read_text(encoding="utf-8"))
    feats = P.market_feature_table(spec)
    tasks = {}
    for t in spec.cfg["tasks"]:
        task = TASKS[t]
        frame = P.D.prepare(P.load_view(spec.build_dir, task, spec.split_cfg, reveal_test=False), feats, task)
        ml = pl.read_parquet(spec.data_out / "predictions" / f"{t}.parquet")
        if logical_hash(ml) != fit_man["output_hashes"][f"predictions/{t}"]:
            raise RuntimeError(f"{t}: predictions changed since the fit manifest")
        tasks[t] = P.freeze_task(spec, task, frame, ml, chosen[t])
        event(P.LOG, "task_done", stage="freeze", task=t)
    cut = P.regime_cutpoints(spec, feats)
    p4 = json.loads((ROOT / spec.cfg["phase4_run_manifest"]).read_text(encoding="utf-8"))
    freeze = {"phase": "5", "frozen_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "source_revision": git,
              "code_version": code, "config_sha256": spec.cfg_sha256,
              "preregistration": spec.preregistration,
              "preregistration_sha256": sha256_file(ROOT / spec.preregistration) if spec.preregistration and (ROOT / spec.preregistration).is_file() else None,
              "phase3_lineage_sha256": P.manifest_base(spec, "freeze", git, code)["phase3_lineage_sha256"],
              "phase4_run_content_sha256": p4["content_sha256"], "prediction_hashes": fit_man["output_hashes"],
              "selection": chosen, "tasks": tasks, "regime_cutpoints": cut, "evidence_status": spec.evidence}
    P._json(spec.reports / "freeze.json", freeze)
    return {t: {"selected": v["selected"], "validation_rel_improvement": v["validation_primary_comparison"]["rel_improvement"],
                "equivalence_attainable": v["precision_rule"]["equivalence_attainable"]} for t, v in tasks.items()}


def run_evaluate(spec: P.Spec, unlock_entry: dict[str, Any] | None) -> dict[str, Any]:
    git, code = git_state(ROOT), code_version()
    freeze = json.loads((spec.reports / "freeze.json").read_text(encoding="utf-8"))
    feats = P.market_feature_table(spec)
    results = {}
    for t in spec.cfg["tasks"]:
        task = TASKS[t]
        frame = P.D.prepare(P.load_view(spec.build_dir, task, spec.split_cfg, reveal_test=True), feats, task)
        ml = pl.read_parquet(spec.data_out / "predictions" / f"{t}.parquet")
        if logical_hash(ml) != freeze["prediction_hashes"][f"predictions/{t}"]:
            raise RuntimeError(f"{t}: predictions differ from the frozen hashes")
        results[t] = P.evaluate_task(spec, task, frame, ml, freeze, freeze["regime_cutpoints"])
        event(P.LOG, "task_done", stage="evaluate", task=t)
    P.apply_holm(results, float(spec.cfg["evaluation"]["holm_alpha"]))
    out = spec.reports / "test"
    hashes = {
        "metrics": P._csv(pl.DataFrame([m for r in results.values() for m in r["metrics"]], infer_schema_length=None), out / "test_metrics.csv"),
        "primary": P._csv(pl.DataFrame([{"task": t, "model": r["selected"], "reference": r["primary_reference"], **r["primary"]}
                                        for t, r in results.items()], infer_schema_length=None), out / "primary_comparisons.csv"),
        "secondary": P._csv(pl.DataFrame([{"task": t, **s} for t, r in results.items() for s in r["secondary"]],
                                         infer_schema_length=None), out / "secondary_comparisons.csv"),
        "slices": P._csv(pl.DataFrame([s for r in results.values() for s in r["slices"]], infer_schema_length=None), out / "slices.csv"),
    }
    q = [{"task": t, **r["q90"]} for t, r in results.items() if r["q90"]]
    if q:
        hashes["q90"] = P._csv(pl.DataFrame(q, infer_schema_length=None), out / "q90.csv")
    hashes["results"] = P._json(out / "test_results.json", {"unlock": unlock_entry, "results": results})
    man = {**P.manifest_base(spec, "evaluate", git, code), "unlock": unlock_entry, "freeze_sha256": sha256_file(spec.reports / "freeze.json"),
           "output_hashes": hashes}
    P._json(out / "evaluate_manifest.json", man)
    return {t: {"verdict": r["primary"]["verdict"], "rel_improvement": r["primary"]["rel_improvement"],
                "p_holm": r["primary"]["p_holm"]} for t, r in results.items()}


# ----------------------------------------------------------------------------- fixture
FIXTURE_SPLIT = {"id": "fixture-synthetic-split", "version": 1, "unassigned_label": "unassigned",
                 "boundaries": {"train": {"start": "2021-06-01", "end": "2022-10-31", "status": "ACCEPTED"},
                                "validation": {"start": "2022-11-01", "end": "2022-12-30", "status": "ACCEPTED"},
                                "test": {"start": "2023-01-03", "end": "2023-04-03", "status": "ACCEPTED"}}}


def fixture_spec(out: Path) -> P.Spec:
    """Build the Phase 3 fixture and the Phase 4 fixture baselines, then a small Phase 5 config."""
    sys.path.insert(0, str(ROOT / "scripts" / "phase4"))
    from marketpulse.baselines import EVIDENCE_SYNTHETIC
    from marketpulse.baselines.evaluate import RunSpec, run_baselines
    from marketpulse.datasets import fixtures as fx
    from marketpulse.datasets.contracts import Phase3Inputs
    from marketpulse.datasets.pipeline import build_all
    build = out / "phase3_fixture_build"
    if not (build / "lineage.json").is_file():
        build_all(Phase3Inputs.checked(fx.bars(), fx.security_master(), fx.news(), fx.coverage()), build, "fixture-dsv1", "fixture")
    p4 = out / "phase4_fixture"
    split_sha = hashlib.sha256(json.dumps(FIXTURE_SPLIT, sort_keys=True).encode()).hexdigest()
    if not (p4 / "run_manifest.json").is_file():
        bl = load_config("configs/baselines/baselines_v1.yaml")
        run_baselines(RunSpec(build, bl.data, bl.sha256, FIXTURE_SPLIT, split_sha, {"type": "static", "fit_partitions": ["train"]},
                              p4, EVIDENCE_SYNTHETIC, "mp5 fixture"))
    cfg = json.loads(json.dumps(load_config(CFG).data))
    cfg["folds"] = {"windows": [{"name": "W1", "start": "2022-09-01", "end": "2022-09-30"},
                                {"name": "W2", "start": "2022-10-01", "end": "2022-10-31"}],
                    "frozen_validation": True, "fit_partitions": ["train"], "embargo_sessions": 1}
    cfg["models"]["M2"].update(budget=2, max_rounds=40, early_stopping_rounds=10)
    cfg["models"]["M2"]["ranges"]["min_data_in_leaf"] = [5, 20]
    cfg["threads"] = 2
    return P.Spec(ROOT, cfg, hashlib.sha256(json.dumps(cfg, sort_keys=True).encode()).hexdigest(), FIXTURE_SPLIT, split_sha,
                  build, p4 / "predictions", out / "reports", out / "data", P.EVIDENCE_SYNTHETIC, None, "mp5 fixture", True)


def run_fixture(out: Path) -> dict[str, Any]:
    spec = fixture_spec(out)
    sel = run_select(spec)
    fit = run_fit(spec)
    frz = run_freeze(spec)
    ev = run_evaluate(spec, {"synthetic": True, "note": "fixture: no test lock"})
    return {"evidence_status": spec.evidence, "selected": sel["selected"], "freeze": frz, "evaluate": ev,
            "predictions": fit["predictions"]}


# ----------------------------------------------------------------------------- CLI
def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="mp5", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="command", required=True)
    for name in ("precheck", "select", "fit", "freeze", "evaluate", "fixture"):
        s = sub.add_parser(name)
        s.add_argument("--dry-run", action="store_true")
        if name == "precheck":
            s.add_argument("--json")
        if name == "fixture":
            s.add_argument("--out", default=str(ROOT / "data" / "processed" / "phase5_fixture"))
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
        spec = real_spec(" ".join(["mp5.py", *(argv if argv is not None else sys.argv[1:])]))
        checks = check_all(spec)
        if a.command == "precheck":
            res = {"status": overall(checks), "checks": checks}
            if a.json and not a.dry_run:
                Path(a.json).parent.mkdir(parents=True, exist_ok=True)
                Path(a.json).write_text(json.dumps(res, indent=1) + "\n", encoding="utf-8")
            print(json.dumps(res, indent=1))
            return EXIT_OK if res["status"] == "READY" else EXIT_BLOCKED
        allow = ("P5-G7",) if a.command == "evaluate" else ()
        if overall(checks, allow) != "READY":
            print(json.dumps({"status": "BLOCKED", "failing": [c for c in checks if c["status"] != "PASS" and c["id"] not in allow]}, indent=1))
            return EXIT_BLOCKED
        if a.dry_run:
            print(json.dumps({"would_run": a.command, "reports": str(spec.reports), "data": str(spec.data_out)}))
            return EXIT_OK
        if a.command == "select":
            res2 = run_select(spec)
        elif a.command == "fit":
            res2 = run_fit(spec)
        elif a.command == "freeze":
            res2 = run_freeze(spec)
        else:
            try:
                entry = require_logged_unlock(ROOT, spec.preregistration or "")
            except TestLockError as exc:
                print(json.dumps({"status": "BLOCKED", "error": str(exc)}), file=sys.stderr)
                return EXIT_BLOCKED
            res2 = run_evaluate(spec, entry)
        print(json.dumps({"status": "DONE", **res2}, indent=1, default=str))
        return EXIT_OK
    except ConfigError as exc:
        print(json.dumps({"status": "CONFIG_ERROR", "error": str(exc)}), file=sys.stderr)
        return EXIT_CONFIG


if __name__ == "__main__":
    sys.exit(main())
