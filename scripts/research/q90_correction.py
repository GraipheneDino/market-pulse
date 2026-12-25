"""Post-unlock correction D-057: the Phase 5 secondary q90 comparison (ML q90 vs Q0).

The Phase 5 evaluator (`mp5.py evaluate`, run once after the joint unlock D-052) chose the q90
model as the first name ending in "_q90". `Q0_trailing252_q90` also matches, so
`reports/phase5/test/q90.csv` compares Q0 with itself (rel 0, p 1). The point metrics in
`test_metrics.csv` were not affected.

This script recomputes ONLY that pre-registered secondary comparison with the corrected selector
(`phase5.ml_q90_model`), on the frozen predictions (hash-checked) and the already-unlocked test
labels. It changes no model, no prediction, no primary comparison and no other output. The
original `q90.csv` is kept unchanged; the result goes to `reports/phase5/test/corrections/`.

    python scripts/research/q90_correction.py
"""

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

import polars as pl  # noqa: E402

from marketpulse.lineage.manifest import code_version, logical_hash  # noqa: E402
from marketpulse.ml import phase5 as P  # noqa: E402
from marketpulse.ml.tasks import TASKS  # noqa: E402
from marketpulse.ml.testlock import git_state, require_logged_unlock, sha256_file  # noqa: E402

LABEL = "POST-UNLOCK CORRECTION D-057 (reporting defect fix; no model, prediction or primary result changed)"


def _mp5():  # type: ignore[no-untyped-def]
    spec = importlib.util.spec_from_file_location("mp5_cli", ROOT / "scripts" / "phase5" / "mp5.py")
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    sys.modules["mp5_cli"] = mod
    spec.loader.exec_module(mod)
    return mod


def main() -> int:
    git, code = git_state(ROOT), code_version()
    spec = _mp5().real_spec("python scripts/research/q90_correction.py")
    entry = require_logged_unlock(ROOT, spec.preregistration or "")
    freeze = json.loads((spec.reports / "freeze.json").read_text(encoding="utf-8"))
    feats = P.market_feature_table(spec)
    boot = spec.cfg["evaluation"]["bootstrap"]
    rows = []
    for t in spec.cfg["tasks"]:
        task = TASKS[t]
        if task.kind != "continuous":
            continue
        frame = P.D.prepare(P.load_view(spec.build_dir, task, spec.split_cfg, reveal_test=True), feats, task)
        ml = pl.read_parquet(spec.data_out / "predictions" / f"{t}.parquet")
        if logical_hash(ml) != freeze["prediction_hashes"][f"predictions/{t}"]:
            raise RuntimeError(f"{t}: predictions differ from the frozen hashes")
        refs_cfg = spec.cfg["references"][t]
        refs = [refs_cfg["primary"], *refs_cfg.get("co", []), *refs_cfg.get("context", [])]
        preds = P.all_predictions(spec, task, ml, refs)
        test = P.labelled(frame, task).filter(pl.col("partition") == "test")
        r = P.q90_comparison(preds, test, freeze["tasks"][t]["selected"], boot)
        if r:
            rows.append({"task": t, **r, "label": LABEL})
    out = spec.reports / "test" / "corrections"
    h = P._csv(pl.DataFrame(rows, infer_schema_length=None), out / "q90_corrected.csv")
    man = {**P.manifest_base(spec, "post_unlock_correction", git, code), "label": LABEL, "decision": "D-057",
           "unlock": entry, "freeze_sha256": sha256_file(spec.reports / "freeze.json"),
           "superseded_output": "reports/phase5/test/q90.csv (kept unchanged)", "output_hashes": {"q90_corrected": h}}
    P._json(out / "q90_correction_manifest.json", man)
    print(json.dumps({"status": "DONE", "rows": rows}, indent=1, default=str))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
