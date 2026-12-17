"""Build the Phase 8a dashboard serving store from the real Phase 3 build and Phase 4 run.

D-048: nothing dated after `visible_until` (configs/dashboard/v1.yaml) is written. `--unlock-test`
raises it to the end of the data, and refuses unless the Phase 5 test unlock has been logged in
reports/phase5/test_access_log.jsonl. Its own use is appended to reports/phase8/unlock_log.jsonl.

Run: .venv/Scripts/python -I scripts/phase8/build_serving_store.py [--unlock-test]
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import date, datetime, timezone
from pathlib import Path

import polars as pl

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from marketpulse.core.config import load_config  # noqa: E402
from marketpulse.serving.build import build_store  # noqa: E402

PHASE5_LOG = ROOT / "reports" / "phase5" / "test_access_log.jsonl"
UNLOCK_LOG = ROOT / "reports" / "phase8" / "unlock_log.jsonl"


def phase5_unlocked(log: Path) -> bool:
    """True only if the Phase 5 access log holds a JSON entry with a pre-registration hash
    (PHASE_5_SPECIFICATION §9: time, revision, pre-registration hash)."""
    if not log.is_file():
        return False
    for ln in log.read_text(encoding="utf-8").splitlines():
        try:
            e = json.loads(ln)
        except ValueError:
            continue
        if isinstance(e, dict) and e.get("preregistration_sha256") and e.get("utc") and e.get("revision"):
            return True
    return False


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--unlock-test", action="store_true")
    a = ap.parse_args(argv)
    cfg = load_config("configs/dashboard/v1.yaml").data
    visible = date.fromisoformat(cfg["visible_until"])
    if a.unlock_test:
        if not phase5_unlocked(PHASE5_LOG):
            print(json.dumps({"status": "REFUSED", "reason": "no Phase 5 test unlock recorded (D-048)",
                              "required": str(PHASE5_LOG)}))
            return 3
        visible = date(2099, 12, 31)
        UNLOCK_LOG.parent.mkdir(parents=True, exist_ok=True)
        with UNLOCK_LOG.open("a", encoding="utf-8") as f:
            f.write(json.dumps({"utc": datetime.now(timezone.utc).isoformat(timespec="seconds"), "event": "dashboard_unlock"}) + "\n")
    c = cfg["inputs"]["curated"]
    rd = lambda p: pl.read_parquet(str(ROOT / p / "*.parquet"))  # noqa: E731
    p4 = json.loads((ROOT / cfg["inputs"]["phase4_run"] / "run_manifest.json").read_text(encoding="utf-8"))
    m = build_store(phase3_dir=ROOT / cfg["inputs"]["phase3_build"], phase4_dir=ROOT / cfg["inputs"]["phase4_run"],
                    bars=rd(c["bars"]), security_master=rd(c["security_master"]), membership=rd(c["membership"]),
                    news=rd(c["news"]), cfg=cfg, out_root=ROOT / cfg["store_root"], visible_until=visible,
                    evidence_status=p4["content"]["evidence_status"], universe_version=cfg["universe_version"])
    (ROOT / cfg["store_root"]).mkdir(parents=True, exist_ok=True)
    (ROOT / cfg["store_root"] / "CURRENT").write_text(m["store_id"] + "\n", encoding="utf-8")
    print(json.dumps({"store_id": m["store_id"], "visible_until": m["visible_until"],
                      "tables": {k: v.get("rows") for k, v in m["tables"].items()}}, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
