"""Live, read-only view of the MarketPulse project, collected from files the pipeline already writes.

Sources:
- `logs/*.err` (one JSON event per line) for progress;
- stage markers (manifests and freeze files) under `reports/`;
- `docs/PROJECT_TODO.md`, the decision log and the gate documents;
- `git`;
- the last pytest JUnit file (`logs/pytest_last.xml`);
- a health probe of the local Phase 8a services.

Rules (operator tool, D-054):
- nothing is written;
- the only network calls go to 127.0.0.1;
- test-window results are surfaced only after the logged joint unlock (D-052, D-048);
- news text is never read (D-025).
"""

from __future__ import annotations

import json
import re
import subprocess
import time
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import yaml

STALL_SECONDS = 15 * 60
UNLOCK_LOG = "reports/phase5/test_access_log.jsonl"
JUNIT = "logs/pytest_last.xml"
TODO = "docs/PROJECT_TODO.md"
DECISION_LOG = "docs/decisions/DECISION_LOG.md"
NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)


@dataclass(frozen=True)
class Stage:
    """One step of the research pipeline. `marker` exists once the step has finished."""

    id: str
    phase: str
    label: str
    marker: str
    log: str | None = None
    unit_event: str | None = None
    total: int | None = None
    command: str = ""
    match: tuple[str, ...] = ()


STAGES: tuple[Stage, ...] = (
    Stage("p5_precheck", "5", "Phase 5 · entry gates", "reports/phase5/precheck.json",
          command="scripts/phase5/mp5.py precheck --json reports/phase5/precheck.json"),
    Stage("p5_select", "5", "Phase 5 · model selection on rolling folds (no test access)", "reports/phase5/select_manifest.json",
          "logs/phase5_select.err", "m2_fold_done", None, "scripts/phase5/mp5.py select", ("mp5.py select",)),
    Stage("p5_fit", "5", "Phase 5 · final fit on train", "reports/phase5/fit_manifest.json",
          "logs/phase5_fit.err", "task_done", 4, "scripts/phase5/mp5.py fit", ("mp5.py fit",)),
    Stage("p5_freeze", "5", "Phase 5 · freeze (validation only)", "reports/phase5/freeze.json",
          "logs/phase5_freeze.err", "task_done", 4, "scripts/phase5/mp5.py freeze", ("mp5.py freeze",)),
    Stage("p6_precheck", "6", "Phase 6 · entry gates", "reports/phase6/precheck.json",
          command="scripts/phase6/mp6.py precheck --json reports/phase6/precheck.json"),
    Stage("p6_fit", "6", "Phase 6 · fit configurations A / B / C", "reports/phase6/fit_manifest.json",
          "logs/phase6_fit.err", "task_done", 4, "scripts/phase6/mp6.py fit", ("mp6.py fit",)),
    Stage("p6_freeze", "6", "Phase 6 · freeze (validation only)", "reports/phase6/freeze.json",
          "logs/phase6_freeze.err", "task_done", 4, "scripts/phase6/mp6.py freeze", ("mp6.py freeze",)),
    Stage("p7_freeze", "7", "Phase 7 · calibrators and intervals frozen", "reports/phase7/freeze.json",
          "logs/phase7_freeze.err", "task_done", 4, "scripts/phase7/mp7.py freeze", ("mp7.py freeze",)),
    Stage("unlock", "5–7", "Joint test unlock (exactly once, D-052)", UNLOCK_LOG,
          "logs/unlock_test.err", None, None, "scripts/research/unlock_test.py", ("unlock_test.py",)),
    Stage("p5_eval", "5", "Phase 5 · test evaluation", "reports/phase5/test/evaluate_manifest.json",
          "logs/phase5_evaluate.err", "task_done", 4, "scripts/phase5/mp5.py evaluate", ("mp5.py evaluate",)),
    Stage("p6_eval", "6", "Phase 6 · test evaluation (P1–P4)", "reports/phase6/test/evaluate_manifest.json",
          "logs/phase6_evaluate.err", "task_done", 4, "scripts/phase6/mp6.py evaluate", ("mp6.py evaluate",)),
    Stage("p7_eval", "7", "Phase 7 · test evaluation (calibration, intervals)", "reports/phase7/test/evaluate_manifest.json",
          "logs/phase7_evaluate.err", "task_done", 4, "scripts/phase7/mp7.py evaluate", ("mp7.py evaluate",)),
)


# ----------------------------------------------------------------------------- small helpers
def _read(path: Path) -> str | None:
    try:
        return path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return None


def _json(path: Path) -> Any:
    text = _read(path)
    if text is None:
        return None
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        return None


def _mtime(path: Path) -> float | None:
    try:
        return path.stat().st_mtime
    except OSError:
        return None


def parse_ts(s: Any) -> float | None:
    """ISO-8601 timestamp (as written by `marketpulse.core.logging`) to epoch seconds."""
    if not isinstance(s, str):
        return None
    try:
        dt = datetime.fromisoformat(s.replace("Z", "+00:00"))
    except ValueError:
        return None
    return (dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)).timestamp()


def read_events(path: Path, keep_other: int = 40) -> tuple[list[dict[str, Any]], list[str]]:
    """JSON log events, plus the last `keep_other` non-JSON lines (tracebacks, warnings)."""
    text = _read(path)
    if text is None:
        return [], []
    events: list[dict[str, Any]] = []
    other: list[str] = []
    for line in text.splitlines():
        s = line.strip()
        if not s:
            continue
        if s.startswith("{"):
            try:
                rec = json.loads(s)
            except json.JSONDecodeError:
                rec = None
            if isinstance(rec, dict) and "event" in rec:
                events.append(rec)
                continue
        other.append(line)
    return events, other[-keep_other:]


def select_total(root: Path, cfg_rel: str = "configs/ml/phase5_v1.yaml") -> int | None:
    """Number of M2 fold fits in Phase 5 selection = budget x folds x feature sets x tasks."""
    try:
        cfg = yaml.safe_load((root / cfg_rel).read_text(encoding="utf-8"))
        folds = len(cfg["folds"]["rolling_years"]) + (1 if cfg["folds"].get("frozen_validation") else 0)
        m2 = cfg["models"]["M2"]
        return int(m2["budget"]) * folds * len(m2["feature_sets"]) * len(cfg["tasks"])
    except (OSError, KeyError, TypeError, ValueError, yaml.YAMLError):
        return None


# ----------------------------------------------------------------------------- processes
PROC_MARKERS = ("scripts/phase", "scripts\\phase", "scripts/research", "scripts\\research", "scripts/monitor",
                "scripts\\monitor", "marketpulse.api", "app/Home.py", "app\\Home.py", "app/monitor", "app\\monitor")


def args_after_interpreter(cmdline: str) -> str:
    s = cmdline.strip()
    if s.startswith('"'):
        end = s.find('"', 1)
        return s[end + 1:].strip() if end > 0 else ""
    parts = s.split(None, 1)
    return parts[1].strip() if len(parts) > 1 else ""


def _cim_date(v: Any) -> float | None:
    m = re.search(r"/Date\((\d+)", str(v or ""))
    return int(m.group(1)) / 1000.0 if m else None


def filter_processes(raw: list[dict[str, Any]], root: Path) -> list[dict[str, Any]]:
    """This project's Python processes. A Windows venv launcher starts the base interpreter with the same arguments:
    the worker inherits the launcher's match and the launcher itself is dropped. Other programs are never listed."""
    root_s = str(root).lower()
    procs = []
    for p in raw:
        cl = str(p.get("CommandLine") or "")
        low = cl.lower()
        procs.append({"pid": p.get("ProcessId"), "parent": p.get("ParentProcessId"), "args": args_after_interpreter(cl),
                      "match": root_s in low or any(m.lower() in low for m in PROC_MARKERS),
                      "memory_mb": round(float(p.get("WorkingSetSize") or 0) / 2**20), "started": _cim_date(p.get("CreationDate"))})
    by_pid = {p["pid"]: p for p in procs}
    launchers = set()
    for p in procs:
        par = by_pid.get(p["parent"])
        if par is not None and par["args"] == p["args"] and (par["match"] or p["match"]):
            p["match"] = True
            launchers.add(par["pid"])
    return [{k: v for k, v in p.items() if k != "match"} for p in procs if p["match"] and p["pid"] not in launchers]


def python_processes(root: Path) -> list[dict[str, Any]] | None:
    """This project's running Python processes (Windows CIM query). None when the query is unavailable."""
    ps = ("Get-CimInstance Win32_Process -Filter \"Name='python.exe'\" | "
          "Select-Object ProcessId,ParentProcessId,CommandLine,WorkingSetSize,CreationDate | ConvertTo-Json -Compress")
    try:
        out = subprocess.run(["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", ps], capture_output=True,
                             text=True, timeout=10, creationflags=NO_WINDOW)
    except (OSError, subprocess.SubprocessError):
        return None
    if out.returncode != 0:
        return None
    try:
        data = json.loads(out.stdout or "[]")
    except json.JSONDecodeError:
        return None
    return filter_processes(data if isinstance(data, list) else [data], root)


# ----------------------------------------------------------------------------- stages
def stage_status(root: Path, st: Stage, now: float, procs: list[dict[str, Any]] | None) -> dict[str, Any]:
    marker = root / st.marker
    m_time = _mtime(marker)
    log = root / st.log if st.log else None
    l_time = _mtime(log) if log else None
    events, other = read_events(log) if log and l_time else ([], [])
    alive = [p for p in (procs or []) if any(m in p["args"] for m in st.match)]
    failed = any("Traceback" in line or "Error" in line.split(":")[0] for line in other)
    if alive:
        status = "running"
    elif m_time is not None and (l_time is None or m_time >= l_time - 2):
        status = "done"
    elif l_time is not None and failed:
        status = "failed"
    elif l_time is not None and procs is None and now - l_time < STALL_SECONDS:
        status = "running"
    elif l_time is not None and m_time is None:
        status = "stopped"
    else:
        status = "waiting"
    units = [e for e in events if st.unit_event and e.get("event") == st.unit_event]
    total = select_total(root) if st.id == "p5_select" else st.total
    out: dict[str, Any] = {"id": st.id, "phase": st.phase, "label": st.label, "status": status, "command": st.command,
                           "marker": st.marker, "marker_mtime": m_time, "log": st.log, "log_mtime": l_time,
                           "units_done": len(units), "units_total": total, "events": len(events),
                           "last_event": events[-1] if events else None, "recent_events": events[-15:], "unit_events": units,
                           "other_lines": other, "processes": alive}
    out.update(progress(units, total, now, status))
    if status == "done":
        out["marker_info"] = marker_info(marker)
    return out


def progress(units: list[dict[str, Any]], total: int | None, now: float, status: str) -> dict[str, Any]:
    """Fraction done, elapsed time and a rough finish estimate from the unit-event rate."""
    ts = [t for t in (parse_ts(u.get("ts")) for u in units) if t is not None]
    res: dict[str, Any] = {"fraction": None, "elapsed_s": None, "eta_s": None, "eta_epoch": None, "rate_s_per_unit": None}
    if total:
        res["fraction"] = 1.0 if status == "done" else min(len(units) / total, 1.0)
    if not ts:
        return res
    first = ts[0] - float(units[0].get("seconds") or 0.0)
    res["elapsed_s"] = (ts[-1] if status == "done" else now) - first
    if len(ts) >= 2 and total and status == "running":
        rate = (ts[-1] - first) / len(ts)
        remaining = max(total - len(ts), 0)
        res["rate_s_per_unit"] = rate
        res["eta_epoch"] = ts[-1] + rate * remaining
        res["eta_s"] = max(res["eta_epoch"] - now, 0.0)
    return res


def marker_info(path: Path) -> dict[str, Any]:
    if path.suffix == ".jsonl":
        text = _read(path) or ""
        return {"entries": sum(1 for line in text.splitlines() if line.strip())}
    d = _json(path)
    if not isinstance(d, dict):
        return {}
    rev = d.get("source_revision") if isinstance(d.get("source_revision"), dict) else {}
    info = {"revision": rev.get("revision"), "dirty": rev.get("dirty"), "seconds": d.get("seconds"),
            "status": d.get("status"), "frozen_utc": d.get("frozen_utc")}
    return {k: v for k, v in info.items() if v is not None}


# ----------------------------------------------------------------------------- documents
ITEM = re.compile(r"^\s*-\s*\[( |x|X|~)\]\s*(.+)$")
SECTION = re.compile(r"^###\s+(.+?)\s*$")


def todo(root: Path) -> dict[str, Any]:
    text = _read(root / TODO)
    if text is None:
        return {"updated": None, "sections": []}
    sections: list[dict[str, Any]] = []
    cur: dict[str, Any] | None = None
    for line in text.splitlines():
        m = SECTION.match(line)
        if m:
            cur = {"section": m.group(1), "items": []}
            sections.append(cur)
            continue
        m = ITEM.match(line)
        if m and cur is not None:
            state = {"x": "done", "X": "done", " ": "todo", "~": "partial"}[m.group(1)]
            txt = m.group(2).strip()
            cur["items"].append({"state": state, "text": txt, "needs_owner": "NEEDS OWNER" in txt})
    upd = re.search(r"\*\*Updated:\*\*\s*([0-9-]+)", text)
    return {"updated": upd.group(1) if upd else None, "sections": [s for s in sections if s["items"]]}


DECISION = re.compile(r"^###\s+(D-\d{3}\w*)\s*·\s*(.+?)\s*$")
STATUS_LINE = re.compile(r"^-\s+\*\*Status:\*\*\s*(.+)$")


def decision_category(status: str) -> str:
    u = status.upper()
    if u.startswith("ACCEPTED"):
        if "INFEASIBLE" in u:
            return "Accepted, infeasible"
        if "DELEGATION" in u:
            return "Accepted by delegation"
        if "OWNER" in u:
            return "Accepted by owner"
        if "ENGINEERING" in u:
            return "Accepted (engineering)"
        return "Accepted"
    for k in ("UNRESOLVED", "PROPOSED", "PROVISIONAL", "CONDITIONAL", "SUPERSEDED", "REJECTED"):
        if u.startswith(k):
            return k.capitalize()
    return "Other"


def decisions(root: Path) -> list[dict[str, Any]]:
    text = _read(root / DECISION_LOG) or ""
    out: list[dict[str, Any]] = []
    for line in text.splitlines():
        m = DECISION.match(line)
        if m:
            out.append({"id": m.group(1), "title": m.group(2), "status": None, "category": "Other"})
            continue
        s = STATUS_LINE.match(line)
        if s and out and out[-1]["status"] is None:
            raw = re.sub(r"[*`]", "", s.group(1)).strip()
            out[-1]["status"] = raw
            out[-1]["category"] = decision_category(raw)
    return out


VERDICT = r"(CONDITIONAL GO|NO-GO|GO)"


def gate_verdict(path: Path) -> str | None:
    """The gate verdict: the bold verdict on a 'Decision' line, else the first bold verdict, else the first mention."""
    text = _read(path)
    if text is None:
        return None
    head = text[:12000]
    for pat in (rf"(?i)decision[^\n]{{0,60}}?\*\*{VERDICT}\*\*", rf"\*\*{VERDICT}\*\*", rf"\b{VERDICT}\b"):
        m = re.search(pat, head)
        if m:
            return m.group(1)
    return "document present"


# ----------------------------------------------------------------------------- git, tests, services
def _git(root: Path, *args: str) -> str | None:
    try:
        r = subprocess.run(["git", *args], cwd=root, capture_output=True, text=True, timeout=15, creationflags=NO_WINDOW)
    except (OSError, subprocess.SubprocessError):
        return None
    return r.stdout if r.returncode == 0 else None


def git_info(root: Path, n: int = 20) -> dict[str, Any]:
    branch = (_git(root, "rev-parse", "--abbrev-ref", "HEAD") or "").strip() or None
    log = _git(root, "log", "-n", str(n), "--format=%h|%cI|%s") or ""
    commits = []
    for line in log.splitlines():
        parts = line.split("|", 2)
        if len(parts) == 3:
            commits.append({"sha": parts[0], "time": parse_ts(parts[1]), "subject": parts[2]})
    status = _git(root, "status", "--porcelain") or ""
    dirty = [line[3:] for line in status.splitlines() if line.strip()]
    return {"branch": branch, "commits": commits, "dirty_files": dirty, "available": branch is not None}


def last_tests(root: Path) -> dict[str, Any] | None:
    p = root / JUNIT
    if not p.is_file():
        return None
    try:
        top = ET.parse(p).getroot()
    except ET.ParseError:
        return None
    suite = top if top.tag == "testsuite" else top.find("testsuite")
    if suite is None:
        return None

    def num(k: str) -> int:
        return int(float(suite.get(k, "0") or 0))
    return {"tests": num("tests"), "failures": num("failures"), "errors": num("errors"), "skipped": num("skipped"),
            "seconds": float(suite.get("time", "0") or 0), "timestamp": suite.get("timestamp"), "mtime": _mtime(p)}


def services(root: Path, timeout: float = 0.6) -> list[dict[str, Any]]:
    """Health of the Phase 8a API and UI, probed on 127.0.0.1 only."""
    try:
        cfg = yaml.safe_load((root / "configs/dashboard/v1.yaml").read_text(encoding="utf-8"))["server"]
    except (OSError, KeyError, TypeError, yaml.YAMLError):
        cfg = {"api_host": "127.0.0.1", "api_port": 8765, "ui_host": "127.0.0.1", "ui_port": 8501}
    checks = [("Forecast API (Phase 8a)", f"http://127.0.0.1:{cfg.get('api_port', 8765)}", "/api/v1/system/health"),
              ("Forecast dashboard (Phase 8a)", f"http://127.0.0.1:{cfg.get('ui_port', 8501)}", "/_stcore/health")]
    try:
        import httpx
    except ImportError:
        return [{"name": n, "url": base, "up": None} for n, base, _ in checks]
    out = []
    for name, base, path in checks:
        try:
            up = httpx.get(base + path, timeout=timeout).status_code == 200
        except httpx.HTTPError:
            up = False
        out.append({"name": name, "url": base, "up": up})
    return out


# ----------------------------------------------------------------------------- results (validation; test only after unlock)
def unlock_entries(root: Path) -> list[dict[str, Any]]:
    text = _read(root / UNLOCK_LOG) or ""
    out = []
    for line in text.splitlines():
        try:
            rec = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(rec, dict):
            out.append(rec)
    return out


def _csv_rows(path: Path) -> list[dict[str, Any]]:
    import csv
    text = _read(path)
    if text is None:
        return []
    return list(csv.DictReader(text.splitlines()))


def phase4_references(root: Path, top: int = 3) -> list[dict[str, Any]]:
    """Best Phase 4 v2 baselines per task on the validation partition (the Phase 5 reference ranking)."""
    rows = []
    d = root / "reports" / "phase4_v2"
    for fname, col in (("baseline_metrics_continuous.csv", "mae_pooled"), ("baseline_metrics_events.csv", "brier")):
        by_task: dict[str, list[tuple[float, str]]] = {}
        for r in _csv_rows(d / fname):
            if r.get("partition") != "validation" or not r.get(col):
                continue
            by_task.setdefault(r["task"], []).append((float(r[col]), r["model"]))
        for task, vals in by_task.items():
            for rank, (v, m) in enumerate(sorted(vals)[:top], 1):
                rows.append({"task": task, "rank": rank, "model": m, "metric": "MAE" if col == "mae_pooled" else "Brier",
                             "validation_loss": v})
    return rows


def selection_leaderboard(events: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Live Phase 5 M2 leaderboard: mean loss over the folds completed so far, per task and configuration."""
    acc: dict[tuple[str, str], list[float]] = {}
    for e in events:
        if e.get("event") == "m2_fold_done" and isinstance(e.get("loss"), (int, float)):
            acc.setdefault((str(e.get("task")), str(e.get("config"))), []).append(float(e["loss"]))
    rows = [{"task": t, "config": c, "folds_done": len(v), "mean_loss_so_far": sum(v) / len(v)} for (t, c), v in acc.items()]
    rows.sort(key=lambda r: (r["task"], -r["folds_done"], r["mean_loss_so_far"]))
    return rows


def phase5_results(root: Path) -> dict[str, Any]:
    rep = root / "reports" / "phase5"
    sel = _json(rep / "selection.json")
    frz = _json(rep / "freeze.json")
    out: dict[str, Any] = {"selection": None, "freeze": None}
    if isinstance(sel, dict):
        out["selection"] = [{"task": t, "selected": v.get("selected"),
                             "candidates": {k: {"score": c.get("score"), "val_loss": c.get("val_loss")}
                                            for k, c in (v.get("candidates") or {}).items()}} for t, v in sel.items()]
    if isinstance(frz, dict):
        rows = []
        for t, v in (frz.get("tasks") or {}).items():
            c = v.get("validation_primary_comparison") or {}
            ref = c.get("loss_reference") or None
            rows.append({"task": t, "selected": v.get("selected"), "reference": v.get("primary_reference"),
                         "loss_model": c.get("loss_model"), "loss_reference": ref, "rel_improvement": c.get("rel_improvement"),
                         "rel_ci95_lo": c["boot_ci95_lo"] / ref if ref and c.get("boot_ci95_lo") is not None else None,
                         "rel_ci95_hi": c["boot_ci95_hi"] / ref if ref and c.get("boot_ci95_hi") is not None else None,
                         "equivalence_attainable": (v.get("precision_rule") or {}).get("equivalence_attainable")})
        out["freeze"] = {"frozen_utc": frz.get("frozen_utc"), "rows": rows}
    return out


def phase6_results(root: Path) -> dict[str, Any] | None:
    frz = _json(root / "reports" / "phase6" / "freeze.json")
    if not isinstance(frz, dict):
        return None
    rows = []
    for t, v in (frz.get("tasks") or {}).items():
        for m in ("C_market_news", "B_news_calendar"):
            c = v.get(m) or {}
            ref = c.get("loss_A") or None
            rows.append({"task": t, "comparison": f"{m} vs A_market", "rel_improvement": c.get("rel_improvement_vs_A"),
                         "rel_ci95_lo": c["boot_ci95_lo"] / ref if ref and c.get("boot_ci95_lo") is not None else None,
                         "rel_ci95_hi": c["boot_ci95_hi"] / ref if ref and c.get("boot_ci95_hi") is not None else None})
    return {"frozen_utc": frz.get("frozen_utc"), "rows": rows}


def phase7_results(root: Path) -> dict[str, Any] | None:
    frz = _json(root / "reports" / "phase7" / "freeze.json")
    if not isinstance(frz, dict):
        return None
    return {"frozen_utc": frz.get("frozen_utc"), "summary": frz.get("summary")}


TEST_FILES = {"5": "reports/phase5/test/primary_comparisons.csv", "6": "reports/phase6/test/primary_P1_P4.csv",
              "7": "reports/phase7/test/primary_H4_H5.csv"}


def test_results(root: Path) -> dict[str, Any] | None:
    """Primary test verdicts, only once the joint unlock is logged (D-052). None while the test window is locked."""
    if not unlock_entries(root):
        return None
    out = {}
    for phase, rel in TEST_FILES.items():
        rows = _csv_rows(root / rel)
        if rows:
            out[phase] = rows
    return out


def _num(rows: list[dict[str, Any]], *cols: str) -> list[dict[str, Any]]:
    """CSV rows with the named columns as floats (None where empty or unparsable)."""
    out = []
    for r in rows:
        r = dict(r)
        for c in cols:
            try:
                r[c] = float(r[c]) if r.get(c) not in (None, "") else None
            except ValueError:
                r[c] = None
        out.append(r)
    return out


def test_report(root: Path) -> dict[str, Any] | None:
    """Readable test-window results for Phases 5-7, only once the joint unlock is logged (D-052). Read-only."""
    if not unlock_entries(root):
        return None
    rel = ("rel_improvement", "rel_ci95_lo", "rel_ci95_hi", "p_holm", "dm_p_two_sided", "loss_model", "loss_reference")
    t5, t6, t7 = root / "reports/phase5/test", root / "reports/phase6/test", root / "reports/phase7/test"
    res6 = _json(t6 / "test_results.json") or {}
    res7 = _json(t7 / "test_results.json") or {}
    return {
        "p5_primary": _num(_csv_rows(t5 / "primary_comparisons.csv"), *rel),
        "p5_secondary": _num(_csv_rows(t5 / "secondary_comparisons.csv"), *rel),
        "p5_q90": _num(_csv_rows(t5 / "corrections" / "q90_corrected.csv"), *rel, "coverage_model", "coverage_reference"),
        "p5_metrics": _num(_csv_rows(t5 / "test_metrics.csv"), "mae", "brier", "roc_auc", "pr_auc"),
        "p6_primary": _num(_csv_rows(t6 / "primary_P1_P4.csv"), *rel, "tost_p_tost", "tost_margin_rel"),
        "p6_secondary": _num(_csv_rows(t6 / "secondary.csv"), *rel),
        "p6_h3": res6.get("H3"),
        "p7_primary": _num(_csv_rows(t7 / "primary_H4_H5.csv"), "diff", "estimate", "boot_ci95_lo", "boot_ci95_hi",
                           "p_family", "p_boot", "p_holm", "rel_improvement", "coverage_static", "coverage_aci"),
        "p7_calibration": _num([r for r in _csv_rows(t7 / "calibration_metrics.csv") if r.get("model") == "phase5_primary"],
                               "brier", "ece_10", "slope", "intercept"),
        "p7_intervals": _num(_csv_rows(t7 / "interval_metrics.csv"), "coverage", "abs_coverage_error", "mean_width_vs_q50",
                             "pinball_q90"),
        "p7_intervals_year": _num([r for r in _csv_rows(t7 / "slices_intervals.csv") if r.get("slice") == "year"],
                                  "coverage"),
        "p7_caveat": res7.get("caveat"),
        "unlock": unlock_entries(root)[0],
    }


# ----------------------------------------------------------------------------- phases
def phases(root: Path, stages: dict[str, dict[str, Any]]) -> list[dict[str, Any]]:
    def st(i: str) -> str:
        return str(stages.get(i, {}).get("status", "waiting"))

    def research(ids: list[str], gate: str) -> tuple[str, str]:
        v = gate_verdict(root / gate)
        if v:
            return v, gate
        sts = [st(i) for i in ids]
        if "failed" in sts:
            return "failed", "see the live jobs view"
        if "running" in sts:
            running = next(stages[i]["label"] for i in ids if st(i) == "running")
            return "running", running
        if all(s == "done" for s in sts):
            return "frozen, awaiting unlock", f"{ids[-1]} done"
        done = sum(s == "done" for s in sts)
        return ("in progress" if done else "pending"), f"{done}/{len(sts)} stages done"

    rows: list[tuple[str, str, str, str]] = [
        ("0", "Pilot configuration", "partial", "frozen configs present; Phase 0 docs missing (D-002)"),
        ("1", "Data feasibility audit", gate_verdict(root / "reports/DATA_SOURCE_DECISION_LOG.md") or "pending",
         "reports/DATA_SOURCE_DECISION_LOG.md"),
        ("2", "Canonical tables and universe", gate_verdict(root / "docs/PHASE_2_GATE_DECISION.md") or "pending",
         "docs/PHASE_2_GATE_DECISION.md"),
        ("3", "Point-in-time dataset", gate_verdict(root / "docs/PHASE_3_GATE_DECISION.md") or "pending",
         "docs/PHASE_3_GATE_DECISION.md"),
        ("4", "Statistical baselines", gate_verdict(root / "docs/PHASE_4_GATE_DECISION.md") or "pending",
         "docs/PHASE_4_GATE_DECISION.md + PHASE_4_V2_GATE_NOTE.md"),
    ]
    for ph, name, ids, gate in (("5", "Market-only ML", ["p5_precheck", "p5_select", "p5_fit", "p5_freeze"], "docs/PHASE_5_GATE_DECISION.md"),
                                ("6", "News value (A / B / C)", ["p6_precheck", "p6_fit", "p6_freeze"], "docs/PHASE_6_GATE_DECISION.md"),
                                ("7", "Calibration, intervals, shift", ["p7_freeze"], "docs/PHASE_7_GATE_DECISION.md")):
        s, ev = research(ids, gate)
        rows.append((ph, name, s, ev))
    p8 = gate_verdict(root / "docs/PHASE_8_GATE_DECISION.md")
    rows.append(("8", "Dashboard and API", p8 or ("8a done" if (root / "docs/PHASE_8A_DASHBOARD.md").is_file() else "pending"),
                 "docs/PHASE_8A_DASHBOARD.md"))
    p9 = gate_verdict(root / "docs/PHASE_9_GATE_DECISION.md")
    rows.append(("9", "Packaging and monitoring (Mode A)", p9 or ("in progress" if (root / "Dockerfile").is_file() else "pending"),
                 "Dockerfile, docs/PHASE_9_GATE_DECISION.md"))
    rows.append(("10", "Final report", "done" if (root / "docs/FINAL_REPORT.md").is_file() else "pending", "docs/FINAL_REPORT.md"))
    return [{"phase": p, "name": n, "status": s, "evidence": e} for p, n, s, e in rows]


# ----------------------------------------------------------------------------- snapshot
AUTO: Any = object()


def snapshot(root: Path, procs: Any = AUTO, svc: Any = AUTO, git: Any = AUTO) -> dict[str, Any]:
    """Everything the monitor shows. Pass `procs`, `svc` or `git` to reuse cached probes (procs=None: unavailable)."""
    now = time.time()
    procs = python_processes(root) if procs is AUTO else procs
    svc = services(root) if svc is AUTO else svc
    git = git_info(root) if git is AUTO else git
    stages = [stage_status(root, s, now, procs) for s in STAGES]
    by_id = {s["id"]: s for s in stages}
    sel_log = root / "logs" / "phase5_select.err"
    sel_events, _ = read_events(sel_log)
    unlocked = unlock_entries(root)
    return {
        "now": now, "root": str(root), "stages": stages, "phases": phases(root, by_id),
        "running": [s for s in stages if s["status"] == "running"], "processes": procs,
        "todo": todo(root), "decisions": decisions(root), "git": git, "tests": last_tests(root), "services": svc,
        "unlock": {"entries": unlocked, "locked": not unlocked},
        "results": {"phase4_references": phase4_references(root), "selection_live": selection_leaderboard(sel_events),
                    "selection_events": [e for e in sel_events if e.get("event") == "m2_fold_done"],
                    "phase5": phase5_results(root), "phase6": phase6_results(root), "phase7": phase7_results(root),
                    "test": test_results(root), "test_report": test_report(root)},
    }
