"""Project monitor collectors (D-054): parsing, stage status, progress, process filtering, the unlock gate."""

from __future__ import annotations

import json
import os
import time
from pathlib import Path

import pytest

from marketpulse.monitor import status as S

ROOT = Path(__file__).resolve().parents[2]


def _write(path: Path, text: str, mtime: float | None = None) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    if mtime is not None:
        os.utime(path, (mtime, mtime))
    return path


def _ev(ts: float, **kw: object) -> str:
    iso = time.strftime("%Y-%m-%dT%H:%M:%S+00:00", time.gmtime(ts))
    return json.dumps({"event": kw.pop("event", "task_done"), "ts": iso, **kw})


def test_todo_parser_states_and_owner_flags(tmp_path: Path) -> None:
    _write(tmp_path / S.TODO, "**Updated:** 2026-12-20.\n\n### A. One\n\n- [x] A1. done\n- [~] A2. half\n"
                              "### B. Two\n- [ ] B1. open **NEEDS OWNER**\n\n### Empty\ntext only\n")
    t = S.todo(tmp_path)
    assert t["updated"] == "2026-12-20"
    assert [s["section"] for s in t["sections"]] == ["A. One", "B. Two"]
    assert [i["state"] for i in t["sections"][0]["items"]] == ["done", "partial"]
    assert t["sections"][1]["items"][0]["needs_owner"] is True


def test_decision_parser_and_categories(tmp_path: Path) -> None:
    _write(tmp_path / S.DECISION_LOG, "### D-001 · Git\n- **Status:** ACCEPTED, done.\n"
                                      "### D-014v2 · Universe\n- **Status:** ACCEPTED 2026-12-20 by delegation (owner)\n"
                                      "### D-022 · Provider\n- **Status:** UNRESOLVED (**blocks Mode B**)\n"
                                      "### D-050 · NLP\n- **Status:** ACCEPTED 2026-12-17 by the project owner\n")
    d = {x["id"]: x["category"] for x in S.decisions(tmp_path)}
    assert d == {"D-001": "Accepted", "D-014v2": "Accepted by delegation", "D-022": "Unresolved", "D-050": "Accepted by owner"}


def test_gate_verdict_prefers_the_decision_line(tmp_path: Path) -> None:
    p = _write(tmp_path / "g.md", "# Gate\nNO-GO appears in a table first.\n## 1. Executive decision: **CONDITIONAL GO**\n")
    assert S.gate_verdict(p) == "CONDITIONAL GO"
    assert S.gate_verdict(tmp_path / "missing.md") is None


def test_real_gate_documents_parse_as_conditional_go() -> None:
    for rel in ("docs/PHASE_2_GATE_DECISION.md", "docs/PHASE_3_GATE_DECISION.md", "docs/PHASE_4_GATE_DECISION.md"):
        assert S.gate_verdict(ROOT / rel) == "CONDITIONAL GO", rel


def test_read_events_separates_json_from_other_lines(tmp_path: Path) -> None:
    p = _write(tmp_path / "x.err", _ev(1e9, task="T") + "\nTraceback (most recent call last):\n{not json\n")
    ev, other = S.read_events(p)
    assert len(ev) == 1 and ev[0]["task"] == "T"
    assert other == ["Traceback (most recent call last):", "{not json"]


def _stage(**kw: object) -> S.Stage:
    base: dict[str, object] = {"id": "x", "phase": "9", "label": "Phase 9 · test", "marker": "reports/x/done.json",
                               "log": "logs/x.err", "unit_event": "task_done", "total": 4, "match": ("mpx.py run",)}
    base.update(kw)
    return S.Stage(**base)  # type: ignore[arg-type]


def test_stage_status_transitions(tmp_path: Path) -> None:
    now = time.time()
    st = _stage()
    assert S.stage_status(tmp_path, st, now, [])["status"] == "waiting"
    log = _write(tmp_path / "logs/x.err", "\n".join(_ev(now - 100 + i * 10) for i in range(2)), mtime=now - 30)
    assert S.stage_status(tmp_path, st, now, None)["status"] == "running"        # no process list: log activity
    assert S.stage_status(tmp_path, st, now, [])["status"] == "stopped"          # process list says nothing runs
    proc = [{"pid": 1, "parent": 0, "args": "scripts/mpx.py run", "memory_mb": 1, "started": None}]
    assert S.stage_status(tmp_path, st, now, proc)["status"] == "running"
    _write(tmp_path / "reports/x/done.json", json.dumps({"source_revision": {"revision": "abc1234", "dirty": False}}),
           mtime=now - 10)
    done = S.stage_status(tmp_path, st, now, [])
    assert done["status"] == "done" and done["marker_info"]["revision"] == "abc1234" and done["fraction"] == 1.0
    _write(log, log.read_text(encoding="utf-8") + "\nTraceback (most recent call last):\nValueError: boom\n", mtime=now)
    assert S.stage_status(tmp_path, st, now, [])["status"] == "failed"           # a newer failing rerun


def test_progress_fraction_and_eta() -> None:
    now = 1_000_000.0
    units = [{"ts": time.strftime("%Y-%m-%dT%H:%M:%S+00:00", time.gmtime(now - 300 + 100 * i)), "seconds": 100}
             for i in range(3)]
    p = S.progress(units, 6, now, "running")
    assert p["fraction"] == 0.5
    assert p["rate_s_per_unit"] == pytest.approx(100.0)
    assert p["eta_epoch"] == pytest.approx(now - 100 + 300)
    assert S.progress(units, 6, now, "done")["fraction"] == 1.0


def test_select_total_matches_the_phase5_config() -> None:
    assert S.select_total(ROOT) == 12 * 5 * 1 * 4


def test_process_filter_keeps_project_workers_only(tmp_path: Path) -> None:
    root = tmp_path / "market-pulse"
    raw = [
        {"ProcessId": 10, "ParentProcessId": 1, "CommandLine": f"{root}\\.venv\\Scripts\\python.exe scripts/phase5/mp5.py select",
         "WorkingSetSize": 4 * 2**20},
        {"ProcessId": 11, "ParentProcessId": 10, "CommandLine": '"C:\\Py311\\python.exe" scripts/phase5/mp5.py select',
         "WorkingSetSize": 2048 * 2**20, "CreationDate": "/Date(1797767213473)/"},
        {"ProcessId": 20, "ParentProcessId": 1, "CommandLine": '"C:\\Py311\\python.exe" C:\\other\\dashboard.py',
         "WorkingSetSize": 2**20},
    ]
    out = S.filter_processes(raw, root)
    assert [p["pid"] for p in out] == [11]
    assert out[0]["args"] == "scripts/phase5/mp5.py select" and out[0]["memory_mb"] == 2048
    assert out[0]["started"] == pytest.approx(1797767213.473)


def test_args_after_interpreter() -> None:
    assert S.args_after_interpreter('"C:\\a b\\python.exe" -m pytest -q') == "-m pytest -q"
    assert S.args_after_interpreter("python.exe x.py") == "x.py"
    assert S.args_after_interpreter("python.exe") == ""


def test_test_results_hidden_until_unlock(tmp_path: Path) -> None:
    _write(tmp_path / S.TEST_FILES["6"], "task,verdict\nRANGE_CONT,inconclusive\n")
    assert S.test_results(tmp_path) is None
    _write(tmp_path / S.UNLOCK_LOG, json.dumps({"utc": "2026-12-21T00:00:00Z", "preregistration_sha256": "x"}) + "\n")
    assert S.test_results(tmp_path) == {"6": [{"task": "RANGE_CONT", "verdict": "inconclusive"}]}


def test_test_report_hidden_until_unlock_and_parses_numbers(tmp_path: Path) -> None:
    _write(tmp_path / "reports/phase6/test/primary_P1_P4.csv",
           "p_id,task,rel_improvement,rel_ci95_lo,rel_ci95_hi,p_holm,tost_p_tost,verdict\nP2,GAP_CONT,-0.0001,-0.0004,0.0003,1.0,,x\n")
    assert S.test_report(tmp_path) is None
    _write(tmp_path / S.UNLOCK_LOG, json.dumps({"utc": "2026-12-21T00:00:00Z", "preregistration_sha256": "x"}) + "\n")
    rep = S.test_report(tmp_path)
    assert rep is not None and rep["p5_primary"] == []
    row = rep["p6_primary"][0]
    assert row["rel_improvement"] == -0.0001 and row["tost_p_tost"] is None


def test_snapshot_on_the_repository_without_probes() -> None:
    snap = S.snapshot(ROOT, procs=None, svc=[], git={"branch": None, "commits": [], "dirty_files": [], "available": False})
    assert {s["id"] for s in snap["stages"]} == {s.id for s in S.STAGES}
    assert [p["phase"] for p in snap["phases"]] == [str(i) for i in range(11)]
    assert snap["todo"]["sections"] and snap["decisions"]
    if snap["unlock"]["locked"]:
        assert snap["results"]["test"] is None
