"""Single joint test unlock for Phases 5-7 (D-052).

    .venv/Scripts/python scripts/research/unlock_test.py --check             # readiness only; changes nothing
    .venv/Scripts/python scripts/research/unlock_test.py                     # unlock once, then run the evaluations
    .venv/Scripts/python scripts/research/unlock_test.py --evaluate-only 6 7 # finish evaluations after a crash

Readiness (`marketpulse.ml.testlock.unlock_ready`):
- the tree is clean;
- the three pre-registrations and the three freeze files are committed unchanged;
- no earlier unlock exists for any of them.

Then:
  1. append one entry per pre-registration to reports/phase5/test_access_log.jsonl, all with the pre-unlock git state;
  2. commit the log, so every evaluation runs on a clean, recorded revision;
  3. for Phase 5, 6 and 7 in turn: run `evaluate` (logs in logs/phase<N>_evaluate.{json,err}), then commit that
     phase's test outputs.
The unlock is final. An evaluation that crashes may be completed with --evaluate-only after a fix. Re-running an
evaluation to obtain a different result is prohibited (research plan §12).
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path
from typing import Any, Callable

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from marketpulse.ml import testlock as TL  # noqa: E402

EXIT_OK, EXIT_BLOCKED, EXIT_FAILED = 0, 3, 4
PHASES: tuple[tuple[str, str, str, str], ...] = (
    ("5", "experiments/preregistrations/phase5_v1.md", "reports/phase5/freeze.json", "scripts/phase5/mp5.py"),
    ("6", "experiments/preregistrations/phase6_v1.md", "reports/phase6/freeze.json", "scripts/phase6/mp6.py"),
    ("7", "experiments/preregistrations/phase7_v1.md", "reports/phase7/freeze.json", "scripts/phase7/mp7.py"),
)
Runner = Callable[..., Any]


def _commit(run: Runner, paths: list[str], message: str) -> int:
    run(["git", "add", "--", *paths], cwd=ROOT, check=False)
    return int(run(["git", "commit", "-q", "-m", message, "--", *paths], cwd=ROOT, check=False).returncode)


def evaluate(run: Runner, phases: list[str], trailer: str) -> list[dict[str, Any]]:
    out = []
    for ph, _, _, script in PHASES:
        if ph not in phases:
            continue
        logs = ROOT / "logs"
        logs.mkdir(exist_ok=True)
        with (logs / f"phase{ph}_evaluate.json").open("w", encoding="utf-8") as fo, \
             (logs / f"phase{ph}_evaluate.err").open("w", encoding="utf-8") as fe:
            rc = int(run([sys.executable, script, "evaluate"], cwd=ROOT, stdout=fo, stderr=fe, check=False).returncode)
        rec: dict[str, Any] = {"phase": ph, "evaluate_rc": rc}
        if rc == 0:
            rec["commit_rc"] = _commit(run, [f"reports/phase{ph}/test"],
                                       f"Phase {ph} test evaluation (after the joint unlock, D-052){trailer}")
        out.append(rec)
        if rc != 0:
            break
    return out


def main(argv: list[str] | None = None, run: Runner = subprocess.run) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--check", action="store_true", help="report readiness and exit")
    ap.add_argument("--evaluate-only", nargs="*", metavar="PHASE", help="run these evaluations (unlock must be logged)")
    ap.add_argument("--message-trailer", default="", help="text appended to the commit messages")
    a = ap.parse_args(argv)
    trailer = f"\n\n{a.message_trailer}" if a.message_trailer else ""
    preregs, freezes = [p[1] for p in PHASES], [p[2] for p in PHASES]
    if a.evaluate_only is not None:
        phases = a.evaluate_only or [p[0] for p in PHASES]
        logged = {e.get("preregistration") for e in TL.read_log(ROOT)}
        missing = [p[1] for p in PHASES if p[0] in phases and p[1] not in logged]
        if missing:
            print(json.dumps({"status": "BLOCKED", "error": "no logged unlock for " + ", ".join(missing)}))
            return EXIT_BLOCKED
        res = evaluate(run, phases, trailer)
        print(json.dumps({"status": "DONE" if all(r["evaluate_rc"] == 0 for r in res) else "FAILED", "evaluations": res}, indent=1))
        return EXIT_OK if all(r["evaluate_rc"] == 0 for r in res) and len(res) == len(phases) else EXIT_FAILED
    problems = TL.unlock_ready(ROOT, preregs, freezes)
    if a.check or problems:
        print(json.dumps({"status": "READY" if not problems else "BLOCKED", "problems": problems}, indent=1))
        return EXIT_OK if not problems else EXIT_BLOCKED
    state = TL.git_state(ROOT)
    entries = [TL.append_unlock(ROOT, ph, prereg, "joint test unlock for Phases 5-7 (D-052)", state)
               for ph, prereg, _, _ in PHASES]
    crc = _commit(run, [TL.LOG_REL], f"Joint test unlock (D-052): log entries for Phases 5-7{trailer}")
    if crc != 0:
        print(json.dumps({"status": "FAILED", "error": "could not commit the unlock log", "entries": entries}, indent=1))
        return EXIT_FAILED
    res = evaluate(run, [p[0] for p in PHASES], trailer)
    ok = all(r["evaluate_rc"] == 0 for r in res) and len(res) == len(PHASES)
    print(json.dumps({"status": "DONE" if ok else "FAILED", "entries": entries, "evaluations": res}, indent=1))
    return EXIT_OK if ok else EXIT_FAILED


if __name__ == "__main__":
    sys.exit(main())
