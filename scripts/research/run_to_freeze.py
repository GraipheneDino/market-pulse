"""Run the pre-unlock stages in order, committing each stage's outputs so the next stage sees a clean revision.

    .venv/Scripts/python scripts/research/run_to_freeze.py [--from STAGE] [--message-trailer TEXT]

Stages: p5_fit, p5_freeze, p6_precheck, p6_fit, p6_freeze, p7_precheck, p7_freeze.
Logs: logs/<stage>.json (stdout) and logs/<stage>.err (JSON events, read by the live monitor); logs/run_to_freeze.log.
Stops at the first failing stage. It never unlocks the test window (that is scripts/research/unlock_test.py).
"""

from __future__ import annotations

import argparse
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PY = sys.executable
STAGES = [
    ("p5_fit", ["scripts/phase5/mp5.py", "fit"], "logs/phase5_fit", ["reports/phase5"]),
    ("p5_freeze", ["scripts/phase5/mp5.py", "freeze"], "logs/phase5_freeze", ["reports/phase5"]),
    ("p6_precheck", ["scripts/phase6/mp6.py", "precheck", "--json", "reports/phase6/precheck.json"], "logs/phase6_precheck",
     ["reports/phase6"]),
    ("p6_fit", ["scripts/phase6/mp6.py", "fit"], "logs/phase6_fit", ["reports/phase6"]),
    ("p6_freeze", ["scripts/phase6/mp6.py", "freeze"], "logs/phase6_freeze", ["reports/phase6"]),
    ("p7_precheck", ["scripts/phase7/mp7.py", "precheck", "--json", "reports/phase7/precheck.json"], "logs/phase7_precheck",
     ["reports/phase7"]),
    ("p7_freeze", ["scripts/phase7/mp7.py", "freeze"], "logs/phase7_freeze", ["reports/phase7"]),
]


def log(msg: str) -> None:
    with (ROOT / "logs" / "run_to_freeze.log").open("a", encoding="utf-8") as fh:
        fh.write(f"{time.strftime('%Y-%m-%dT%H:%M:%S')} {msg}\n")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--from", dest="start", default=STAGES[0][0])
    ap.add_argument("--message-trailer", default="")
    a = ap.parse_args()
    trailer = f"\n\n{a.message_trailer}" if a.message_trailer else ""
    (ROOT / "logs").mkdir(exist_ok=True)
    names = [s[0] for s in STAGES]
    for name, cmd, logbase, outputs in STAGES[names.index(a.start):]:
        log(f"start {name}")
        t0 = time.time()
        with open(ROOT / f"{logbase}.json", "w", encoding="utf-8") as fo, open(ROOT / f"{logbase}.err", "w", encoding="utf-8") as fe:
            rc = subprocess.call([PY, *cmd], cwd=ROOT, stdout=fo, stderr=fe)
        log(f"end {name} rc={rc} seconds={time.time() - t0:.0f}")
        if rc != 0:
            log(f"STOP: {name} failed")
            return rc
        subprocess.call(["git", "add", "--", *outputs], cwd=ROOT)
        crc = subprocess.call(["git", "commit", "-q", "-m", f"{name}: outputs (pre-unlock, no test labels){trailer}", "--", *outputs],
                              cwd=ROOT)
        log(f"commit {name} rc={crc}")
    log("DONE: all pre-unlock stages finished; next is scripts/research/unlock_test.py --check")
    return 0


if __name__ == "__main__":
    sys.exit(main())
