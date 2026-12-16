"""Shared helpers for Phase 4 runner tests (synthetic fixture only)."""

from __future__ import annotations

import hashlib
import importlib.util
import json
import sys
from pathlib import Path
from types import ModuleType

ROOT = Path(__file__).resolve().parents[1]


def mp4() -> ModuleType:
    spec = importlib.util.spec_from_file_location("mp4_cli", ROOT / "scripts" / "phase4" / "mp4.py")
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    sys.modules["mp4_cli"] = mod
    spec.loader.exec_module(mod)
    return mod


def build_phase3_fixture(out: Path) -> Path:
    from marketpulse.datasets import fixtures as fx
    from marketpulse.datasets.contracts import Phase3Inputs
    from marketpulse.datasets.pipeline import build_all

    build_all(Phase3Inputs.checked(fx.bars(), fx.security_master(), fx.news(), fx.coverage()), out, "fixture-dsv1", "fixture")
    return out


def run(build_dir: Path, out: Path) -> dict:  # type: ignore[type-arg]
    from marketpulse.baselines import EVIDENCE_SYNTHETIC
    from marketpulse.baselines.evaluate import RunSpec, run_baselines
    from marketpulse.core.config import load_config

    m = mp4()
    cfg = load_config("configs/baselines/baselines_v1.yaml")
    sha = hashlib.sha256(json.dumps(m.FIXTURE_SPLIT, sort_keys=True).encode()).hexdigest()
    return run_baselines(RunSpec(build_dir, cfg.data, cfg.sha256, m.FIXTURE_SPLIT, sha, m.FIXTURE_SCHEDULE, out,
                                 EVIDENCE_SYNTHETIC, "pytest"))
