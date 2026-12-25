"""Joint test unlock script (D-052): refuses when not ready, logs once, commits, evaluates in order."""

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path
from types import ModuleType, SimpleNamespace
from typing import Any

import pytest

ROOT = Path(__file__).resolve().parents[2]


def cli() -> ModuleType:
    spec = importlib.util.spec_from_file_location("unlock_cli", ROOT / "scripts" / "research" / "unlock_test.py")
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    sys.modules["unlock_cli"] = mod
    spec.loader.exec_module(mod)
    return mod


class FakeRun:
    def __init__(self, fail_phase: str | None = None) -> None:
        self.calls: list[list[str]] = []
        self.fail_phase = fail_phase

    def __call__(self, cmd: list[str], **_kw: Any) -> SimpleNamespace:
        self.calls.append([str(c) for c in cmd])
        rc = 1 if self.fail_phase and any(f"phase{self.fail_phase}/mp{self.fail_phase}.py" in str(c) for c in cmd) else 0
        return SimpleNamespace(returncode=rc)


@pytest.fixture
def mod(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> ModuleType:
    m = cli()
    monkeypatch.setattr(m, "ROOT", tmp_path)          # evaluation logs go to a temp dir
    return m


def test_check_reports_problems_and_changes_nothing(mod: ModuleType, monkeypatch: pytest.MonkeyPatch,
                                                    capsys: pytest.CaptureFixture[str]) -> None:
    monkeypatch.setattr(mod.TL, "unlock_ready", lambda *a: ["working tree is dirty"])
    appended: list[Any] = []
    monkeypatch.setattr(mod.TL, "append_unlock", lambda *a, **k: appended.append(a))
    run = FakeRun()
    assert mod.main(["--check"], run=run) == 3
    assert not appended and not run.calls
    assert "working tree is dirty" in capsys.readouterr().out


def test_not_ready_refuses_without_logging(mod: ModuleType, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(mod.TL, "unlock_ready", lambda *a: ["already unlocked once: x"])
    appended: list[Any] = []
    monkeypatch.setattr(mod.TL, "append_unlock", lambda *a, **k: appended.append(a))
    run = FakeRun()
    assert mod.main([], run=run) == 3
    assert not appended and not run.calls


def test_unlock_logs_three_entries_with_one_state_then_evaluates_in_order(mod: ModuleType, monkeypatch: pytest.MonkeyPatch,
                                                                          capsys: pytest.CaptureFixture[str]) -> None:
    monkeypatch.setattr(mod.TL, "unlock_ready", lambda *a: [])
    state = {"revision": "abc", "dirty": False}
    monkeypatch.setattr(mod.TL, "git_state", lambda root: state)
    seen: list[tuple[str, Any]] = []
    monkeypatch.setattr(mod.TL, "append_unlock", lambda root, ph, prereg, purpose, st: seen.append((ph, st)) or {"phase": ph})
    run = FakeRun()
    assert mod.main(["--message-trailer", "T"], run=run) == 0
    assert [p for p, _ in seen] == ["5", "6", "7"] and all(st is state for _, st in seen)
    flat = [" ".join(c) for c in run.calls]
    commit_log = next(i for i, c in enumerate(flat) if c.startswith("git commit") and mod.TL.LOG_REL in c)
    evals = [i for i, c in enumerate(flat) if c.endswith(" evaluate")]
    assert len(evals) == 3 and commit_log < evals[0]
    assert ["mp5.py" in flat[evals[0]], "mp6.py" in flat[evals[1]], "mp7.py" in flat[evals[2]]] == [True] * 3
    out = json.loads(capsys.readouterr().out)
    assert out["status"] == "DONE" and all(e["commit_rc"] == 0 for e in out["evaluations"])


def test_failed_evaluation_stops_later_phases(mod: ModuleType, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(mod.TL, "unlock_ready", lambda *a: [])
    monkeypatch.setattr(mod.TL, "git_state", lambda root: {"revision": "abc", "dirty": False})
    monkeypatch.setattr(mod.TL, "append_unlock", lambda *a, **k: {})
    run = FakeRun(fail_phase="6")
    assert mod.main([], run=run) == 4
    assert not any("mp7.py" in " ".join(c) for c in run.calls)


def test_evaluate_only_requires_logged_entries(mod: ModuleType, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(mod.TL, "read_log", lambda root: [{"preregistration": "experiments/preregistrations/phase5_v1.md"}])
    run = FakeRun()
    assert mod.main(["--evaluate-only", "6"], run=run) == 3 and not run.calls
    assert mod.main(["--evaluate-only", "5"], run=run) == 0
    assert any("mp5.py" in " ".join(c) for c in run.calls)
