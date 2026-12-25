"""Single, logged test unlock (PHASE_5_SPECIFICATION §9; research plan §12).

One unlock per pre-registration. The unlock is refused unless:
- the working tree is clean (the logged revision then identifies the exact code);
- every required pre-registration and freeze file exists and is committed unchanged;
- no earlier unlock exists for the same pre-registration hash.
Each entry is appended to `reports/phase5/test_access_log.jsonl` with `utc`, `revision`,
`preregistration_sha256` (the fields the dashboard unlock checks, D-048), `phase` and `purpose`.
"""

from __future__ import annotations

import hashlib
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

LOG_REL = "reports/phase5/test_access_log.jsonl"


class TestLockError(RuntimeError):
    pass


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _git(root: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(["git", *args], cwd=root, capture_output=True, text=True)


def git_state(root: Path) -> dict[str, Any]:
    rev = _git(root, "rev-parse", "HEAD")
    st = _git(root, "status", "--porcelain")
    if rev.returncode != 0:
        return {"revision": None, "dirty": None}
    return {"revision": rev.stdout.strip(), "dirty": bool(st.stdout.strip())}


def is_committed_unchanged(root: Path, rel: str) -> bool:
    if _git(root, "ls-files", "--error-unmatch", rel).returncode != 0:
        return False
    return _git(root, "diff", "--quiet", "HEAD", "--", rel).returncode == 0


def commit_of(root: Path, rel: str) -> str | None:
    r = _git(root, "log", "-n", "1", "--format=%H", "--", rel)
    return r.stdout.strip() or None


def read_log(root: Path) -> list[dict[str, Any]]:
    p = root / LOG_REL
    if not p.is_file():
        return []
    return [json.loads(line) for line in p.read_text(encoding="utf-8").splitlines() if line.strip()]


def unlock_ready(root: Path, preregs: list[str], freezes: list[str]) -> list[str]:
    """Problems that block an unlock (empty list = ready)."""
    problems = []
    st = git_state(root)
    if st["revision"] is None:
        problems.append("not a git repository")
    elif st["dirty"]:
        problems.append("working tree is dirty")
    for rel in preregs + freezes:
        if not (root / rel).is_file():
            problems.append(f"missing {rel}")
        elif not is_committed_unchanged(root, rel):
            problems.append(f"not committed unchanged: {rel}")
    logged = {e.get("preregistration_sha256") for e in read_log(root)}
    for rel in preregs:
        if (root / rel).is_file() and sha256_file(root / rel) in logged:
            problems.append(f"already unlocked once: {rel}")
    return problems


def append_unlock(root: Path, phase: str, prereg: str, purpose: str, state: dict[str, Any] | None = None) -> dict[str, Any]:
    """Append one unlock entry. `state` (git state captured before the first entry) lets a joint unlock record the
    same clean revision for every entry, although each append modifies the log."""
    st = state if state is not None else git_state(root)
    entry = {"utc": datetime.now(timezone.utc).isoformat(timespec="seconds"), "revision": st["revision"],
             "dirty": st["dirty"], "phase": phase, "preregistration": prereg,
             "preregistration_sha256": sha256_file(root / prereg),
             "preregistration_commit": commit_of(root, prereg), "purpose": purpose}
    p = root / LOG_REL
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(entry, sort_keys=True) + "\n")
    return entry


def require_logged_unlock(root: Path, prereg: str) -> dict[str, Any]:
    """Evaluation code calls this before revealing test labels."""
    sha = sha256_file(root / prereg)
    for e in read_log(root):
        if e.get("preregistration_sha256") == sha:
            return e
    raise TestLockError(f"no logged test unlock for {prereg} (sha {sha[:12]}…); run scripts/research/unlock_test.py")
