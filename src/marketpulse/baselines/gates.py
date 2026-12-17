"""Programmatic Phase 4 entry-gate checks (spec section 2.1). Read-only.

Each check returns {id, requirement, status, evidence} with status in
PASS | FAIL | BLOCKED | NEEDS REVIEW. Real-data modelling is permitted only if every
critical check is PASS.
"""

from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path
from typing import Any

import yaml

ROOT = Path(__file__).resolve().parents[3]
REQUIRED_DECISIONS = ("D-000", "D-014", "D-017", "D-034")


def decision_status(log_text: str, did: str) -> str | None:
    m = re.search(rf"^### {did}\b.*?\n- \*\*Status:\*\*\s*([^\n]+)", log_text, flags=re.M | re.S)
    return m.group(1).strip() if m else None


def _gate_text_decision(path: Path) -> str | None:
    if not path.is_file():
        return None
    m = re.search(r"Executive decision[^\n]*?\*\*(NO-GO|CONDITIONAL GO|GO)\b", path.read_text(encoding="utf-8"))
    return m.group(1) if m else "UNPARSEABLE"


def _real_phase3_lineage(root: Path) -> dict[str, Any] | None:
    for p in sorted((root / "data" / "processed").glob("*/lineage.json")):
        c = json.loads(p.read_text(encoding="utf-8"))
        if c.get("content", {}).get("input") == "phase2":
            return {"path": str(p.relative_to(root)), **c}
    return None


def check_all(root: Path = ROOT) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []

    def add(gid: str, req: str, status: str, evidence: str, critical: bool = True) -> None:
        out.append({"id": gid, "requirement": req, "status": status, "evidence": evidence, "critical": critical})

    p2 = _gate_text_decision(root / "docs" / "PHASE_2_GATE_DECISION.md")
    add("G01", "Phase 2 gate explicitly GO for the research track",
        "PASS" if p2 in ("GO", "CONDITIONAL GO") else "FAIL",
        f"docs/PHASE_2_GATE_DECISION.md: {p2 or 'absent'}")
    build = yaml.safe_load((root / "configs" / "dataset_build" / "v1.yaml").read_text(encoding="utf-8"))
    missing = [k for k, v in build["phase2_inputs"].items() if not (root / v).exists()]
    add("G02", "Phase 2 canonical outputs satisfy the Phase 3 input contract",
        "PASS" if not missing else "BLOCKED", f"missing: {missing}" if missing else "all present (contract checked at build)")
    real = _real_phase3_lineage(root)
    add("G03", "Phase 3 rerun on real Phase 2 inputs (not --fixture)", "PASS" if real else "FAIL",
        real["path"] if real else "no data/processed/*/lineage.json with input == phase2")
    p3 = _gate_text_decision(root / "docs" / "PHASE_3_GATE_DECISION.md")
    add("G04", "Phase 3 gate approves real market_only views", "PASS" if p3 in ("GO", "CONDITIONAL GO") else "FAIL",
        f"docs/PHASE_3_GATE_DECISION.md executive decision: {p3}")
    add("G05", "Real dataset manifests, counts, coverage, distributions, missingness, exclusions, leakage results",
        "PASS" if real else "BLOCKED",
        "reports under " + str(Path(real["path"]).parent / "reports") + "; reports/phase3/real_leakage_check.json"
        if real else "requires G03")
    log = (root / "docs" / "decisions" / "DECISION_LOG.md").read_text(encoding="utf-8")
    for did in REQUIRED_DECISIONS:
        st = decision_status(log, did) or "absent"
        add(f"G06:{did}", f"{did} ACCEPTED", "PASS" if st.upper().startswith("ACCEPTED") else "FAIL", st)
    split = yaml.safe_load((root / "configs" / "splits" / "split_v1.yaml").read_text(encoding="utf-8"))
    bst = {k: v.get("status") for k, v in split["boundaries"].items()}
    add("G07", "Train / validation / calibration / test boundaries frozen",
        "PASS" if all(v == "ACCEPTED" for v in bst.values()) else "FAIL", json.dumps(bst))
    bl = yaml.safe_load((root / "configs" / "baselines" / "baselines_v1.yaml").read_text(encoding="utf-8"))
    sch = bl["schedule"]["status"]
    add("G08", "Rolling-origin / refit schedule ACCEPTED (D-041)", "PASS" if sch == "ACCEPTED" else "BLOCKED",
        f"configs/baselines/baselines_v1.yaml schedule.status = {sch}")
    add("G09", "Baseline configuration ACCEPTED (D-040)", "PASS" if bl["status"] == "ACCEPTED" else "NEEDS REVIEW",
        f"status = {bl['status']}", critical=False)
    # G10: test metrics may exist, but no fit may use non-train rows and the configuration may not have
    # changed after test results were produced (that would be selection on the test period).
    import hashlib
    cfg_sha = hashlib.sha256((root / "configs" / "baselines" / "baselines_v1.yaml").read_bytes()).hexdigest()
    run_path = root / "reports" / "phase4" / "run_manifest.json"
    if not run_path.exists():
        add("G10", "Final test period untouched by model selection", "PASS",
            "no real Phase 4 run manifest exists; no model fitted on real data")
    else:
        c = json.loads(run_path.read_text(encoding="utf-8"))["content"]
        train_only = list(c.get("schedule", {}).get("fit_partitions", [])) == ["train"]
        same_cfg = c.get("baseline_config_sha256") == cfg_sha
        add("G10", "Final test period untouched by model selection",
            "PASS" if (train_only and same_cfg) else "NEEDS REVIEW",
            f"existing real run: fit_partitions={c.get('schedule', {}).get('fit_partitions')}, "
            f"config unchanged since run={same_cfg}")
    try:
        rev = subprocess.run(["git", "rev-parse", "HEAD"], cwd=root, capture_output=True, text=True, check=True).stdout.strip()
        dirty = bool(subprocess.run(["git", "status", "--porcelain"], cwd=root, capture_output=True, text=True).stdout.strip())
        add("G11", "Git source revision recorded", "PASS", f"HEAD {rev}" + (" (working tree dirty)" if dirty else ""))
    except (OSError, subprocess.CalledProcessError) as exc:
        add("G11", "Git source revision recorded", "FAIL", repr(exc))
    return out


def overall(checks: list[dict[str, Any]]) -> str:
    return "READY" if all(c["status"] == "PASS" for c in checks if c["critical"]) else "BLOCKED"
