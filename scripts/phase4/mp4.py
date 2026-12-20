"""MarketPulse Phase 4 CLI (statistical baselines).

Exit codes: 0 ok · 2 config error · 3 BLOCKED (entry gates) · 4 check failed.

  precheck [--universe v1|v2] [--json PATH]
                                 evaluate every Phase 4 entry gate (spec 2.1); exit 3 if blocked
  run [--universe v1|v2]         real-data baselines; refuses (exit 3) unless every critical gate passes.
                                 v1 (default): data/processed/phase3 -> reports/phase4
                                 v2 (D-014v2): data/processed/phase3_v2 -> reports/phase4_v2
  run --fixture [--out DIR]      run on the Phase 3 SYNTHETIC fixture with a synthetic split.
                                 Outputs are stamped 'SYNTHETIC - NOT PERFORMANCE EVIDENCE' and
                                 are written under data/ only (never reports/).
All commands accept --dry-run.
"""

from __future__ import annotations

import argparse
import json
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from marketpulse.baselines import EVIDENCE_REAL, EVIDENCE_SYNTHETIC  # noqa: E402
from marketpulse.baselines.gates import UNIVERSES, check_all, overall  # noqa: E402
from marketpulse.core.config import ConfigError, load_config  # noqa: E402

EXIT_OK, EXIT_CONFIG, EXIT_BLOCKED, EXIT_CHECK = 0, 2, 3, 4

# Synthetic split for the fixture universe ONLY (fixture spans 2021-06-01..2023-03-31).
# It is not, and must never be read as, the project split (configs/splits/split_v1.yaml).
FIXTURE_SPLIT = {
    "id": "fixture-synthetic-split", "version": 1, "unassigned_label": "unassigned",
    "boundaries": {
        "train": {"start": "2021-06-01", "end": "2022-10-31", "status": "ACCEPTED"},
        "validation": {"start": "2022-11-01", "end": "2022-12-30", "status": "ACCEPTED"},
        "test": {"start": "2023-01-03", "end": "2023-04-03", "status": "ACCEPTED"},
    },
}
FIXTURE_SCHEDULE = {"type": "static", "fit_partitions": ["train"]}


def cmd_precheck(a: argparse.Namespace) -> int:
    checks = check_all(universe=a.universe)
    res = {"status": overall(checks), "checks": checks}
    text = json.dumps(res, indent=1)
    if a.json and not a.dry_run:
        Path(a.json).parent.mkdir(parents=True, exist_ok=True)
        Path(a.json).write_text(text + "\n", encoding="utf-8")
    print(text)
    return EXIT_BLOCKED if res["status"] == "BLOCKED" else EXIT_OK


def cmd_run(a: argparse.Namespace) -> int:
    import hashlib

    from marketpulse.baselines.evaluate import RunSpec, run_baselines

    cfg = load_config("configs/baselines/baselines_v1.yaml")
    if not a.fixture:
        u = UNIVERSES[a.universe]
        checks = check_all(universe=a.universe)
        if overall(checks) != "READY":
            print(json.dumps({"status": "BLOCKED", "failing": [c for c in checks if c["critical"] and c["status"] != "PASS"]},
                             indent=1))
            return EXIT_BLOCKED
        from marketpulse.baselines.gates import _real_phase3_lineage
        lin = _real_phase3_lineage(ROOT, u["phase3_dir"])
        assert lin is not None  # guaranteed by gate G03
        build_dir = (ROOT / lin["path"]).parent
        split = load_config("configs/splits/split_v1.yaml")
        if cfg.data["schedule"]["status"] != "ACCEPTED":
            return EXIT_BLOCKED
        schedule = dict(cfg.data["schedule"]["proposed"])
        out = Path(a.out or (ROOT / u["phase4_out"]))
        if a.dry_run:
            print(json.dumps({"would_run": "real", "phase3_build": str(build_dir), "split": split.path,
                              "schedule": schedule, "out": str(out)}, indent=1))
            return EXIT_OK
        m = run_baselines(RunSpec(build_dir, cfg.data, cfg.sha256, split.data, split.sha256, schedule, out,
                                  EVIDENCE_REAL, " ".join(sys.argv)))
        print(json.dumps({"status": "DONE", "evidence_status": EVIDENCE_REAL, "out": str(out),
                          "content_sha256": m["content_sha256"], "rows": m["content"]["rows"]}, indent=1))
        return EXIT_OK
    out = Path(a.out or (ROOT / "data" / "processed" / "phase4_fixture"))
    if ROOT / "reports" in out.resolve().parents or out.resolve() == ROOT / "reports":
        print("synthetic outputs may not be written under reports/", file=sys.stderr)
        return EXIT_CONFIG
    if a.dry_run:
        print(json.dumps({"would_run": "fixture", "out": str(out), "split": FIXTURE_SPLIT, "schedule": FIXTURE_SCHEDULE}, indent=1))
        return EXIT_OK
    from marketpulse.datasets import fixtures as fx
    from marketpulse.datasets.contracts import Phase3Inputs
    from marketpulse.datasets.pipeline import build_all

    build_dir = out / "phase3_fixture_build"
    build_all(Phase3Inputs.checked(fx.bars(), fx.security_master(), fx.news(), fx.coverage()), build_dir,
              "fixture-dsv1", "fixture")
    split_sha = hashlib.sha256(json.dumps(FIXTURE_SPLIT, sort_keys=True).encode()).hexdigest()
    m = run_baselines(RunSpec(build_dir, cfg.data, cfg.sha256, FIXTURE_SPLIT, split_sha, FIXTURE_SCHEDULE,
                              out / "results", EVIDENCE_SYNTHETIC, " ".join(sys.argv)))
    print(json.dumps({"status": "DONE", "evidence_status": EVIDENCE_SYNTHETIC, "out": str(out / "results"),
                      "content_sha256": m["content_sha256"], "rows": m["content"]["rows"]}, indent=1))
    return EXIT_OK


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="mp4", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="command", required=True)
    p = sub.add_parser("precheck")
    p.add_argument("--universe", choices=sorted(UNIVERSES), default="v1")
    p.add_argument("--json")
    p.add_argument("--dry-run", action="store_true")
    r = sub.add_parser("run")
    r.add_argument("--fixture", action="store_true")
    r.add_argument("--universe", choices=sorted(UNIVERSES), default="v1")
    r.add_argument("--out")
    r.add_argument("--dry-run", action="store_true")
    a = ap.parse_args(argv)
    try:
        return cmd_precheck(a) if a.command == "precheck" else cmd_run(a)
    except ConfigError as exc:
        print(json.dumps({"status": "CONFIG_ERROR", "error": str(exc)}), file=sys.stderr)
        return EXIT_CONFIG


if __name__ == "__main__":
    sys.exit(main())
