"""Standalone results dashboard: refuses before the unlock, embeds only committed numbers, makes no network requests."""

from __future__ import annotations

import csv
import importlib.util
import json
import re
import sys
from pathlib import Path
from types import ModuleType

import pytest

ROOT = Path(__file__).resolve().parents[2]


def builder() -> ModuleType:
    spec = importlib.util.spec_from_file_location("results_dashboard", ROOT / "scripts" / "report" / "build_results_dashboard.py")
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    sys.modules["results_dashboard"] = mod
    spec.loader.exec_module(mod)
    return mod


def test_template_has_one_data_slot_and_no_external_resources() -> None:
    html = (ROOT / "scripts" / "report" / "results_dashboard_template.html").read_text(encoding="utf-8")
    assert html.count("/*__MARKETPULSE_DATA__*/null") == 1
    assert "default-src 'none'" in html
    assert not re.search(r"""(src|href)\s*=\s*["']https?:""", html)
    assert "innerHTML" not in html


def test_refuses_without_a_logged_unlock(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    b = builder()
    monkeypatch.setattr(b, "UNLOCK_LOG", tmp_path / "missing.jsonl")
    with pytest.raises(SystemExit, match="BLOCKED"):
        b.build()


@pytest.mark.skipif(not (ROOT / "reports" / "phase5" / "test_access_log.jsonl").is_file(), reason="test window still locked")
def test_build_embeds_committed_numbers(tmp_path: Path) -> None:
    b = builder()
    out = tmp_path / "d.html"
    assert b.main(["--out", str(out)]) == 0
    html = out.read_text(encoding="utf-8")
    m = re.search(r"const D = (\{.*?\});\n", html, re.S)
    assert m, "data payload not embedded"
    data = json.loads(m.group(1).replace("<\\/", "</"))
    with (ROOT / "reports" / "phase5" / "test" / "primary_comparisons.csv").open(encoding="utf-8") as fh:
        rows = {r["task"]: float(r["rel_improvement"]) for r in csv.DictReader(fh)}
    assert {r["task"]: r["rel_improvement"] for r in data["p5"]["primary"]} == pytest.approx(rows)
    assert "reports/phase6/test/primary_P1_P4.csv" in data["sources"]
    assert all(len(h) == 64 for k, h in data["sources"].items() if "gitignored" not in h)
