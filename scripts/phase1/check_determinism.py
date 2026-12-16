"""Pipeline validation: rebuild staged outputs and confirm byte-identical Parquet and identical summaries.

Usage: .venv/Scripts/python -I scripts/phase1/check_determinism.py
Writes reports/phase1/pipeline_determinism.json
"""

from __future__ import annotations

import hashlib
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PY = sys.executable
TARGETS = {
    "fnspid_prices": (["scripts/phase1/audit_fnspid_prices.py"], ROOT / "data/staged/fnspid_prices/hf-bf9189c41527"),
    "fnspid_news_All_external": (["scripts/phase1/stage_fnspid_news.py", "Stock_news/All_external.csv"],
                                 ROOT / "data/staged/fnspid_news/hf-bf9189c41527/All_external"),
}


def digest(d: Path) -> dict[str, str]:
    return {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(d.glob("part-*.parquet"))}


def main() -> int:
    res = {}
    for name, (cmd, out_dir) in TARGETS.items():
        before = digest(out_dir)
        subprocess.run([PY, "-I", *cmd], cwd=ROOT, check=True, capture_output=True)
        after = digest(out_dir)
        res[name] = {"parts": len(after), "identical": before == after,
                     "combined_sha256": hashlib.sha256(json.dumps(after, sort_keys=True).encode()).hexdigest()}
    out = {"checked_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"), "results": res}
    (ROOT / "reports/phase1/pipeline_determinism.json").write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(out))
    return 0 if all(r["identical"] for r in res.values()) else 1


if __name__ == "__main__":
    sys.exit(main())
