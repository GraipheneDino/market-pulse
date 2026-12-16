"""Download FNSPID files from a pinned Hugging Face revision, verify SHA-256, write a manifest.

Stdlib only. Resumable (HTTP Range). Raw files are made read-only after verification.

Usage:
    python -I scripts/phase1/download_fnspid.py [--only PATH ...]
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import stat
import sys
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
REPO = "Zihan1004/FNSPID"
REVISION = "bf9189c41527198897d1af3e17b1a0095279fc45"  # HF dataset sha observed 2026-12-16
SNAPSHOT_ID = f"hf-{REVISION[:12]}"
RAW_DIR = ROOT / "data" / "raw" / "fnspid" / SNAPSHOT_ID
MANIFEST = ROOT / "manifests" / "fnspid" / f"{SNAPSHOT_ID}.json"

# path -> (size_bytes, lfs_sha256) as published by the HF tree API at REVISION
FILES: dict[str, tuple[int, str]] = {
    "Stock_price/full_history.zip": (589525596, "03da4fce7ebea90d5715ba3501773d410ae663b617027b338ef000a9955dab91"),
    "Stock_news/All_external.csv": (5731397037, "5d4c018036bd82ca821da71b7a9c0c7db3289642e0fc6f897ea69f4a0c5135c3"),
    "Stock_news/nasdaq_exteral_data.csv": (23232979597, "1a7a3eb8e6b97ec19f286f2cfca3371542bddb272ab1eb8f36e33ad98fa5c4da"),
}
CHUNK = 8 * 1024 * 1024


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _url(path: str) -> str:
    return f"https://huggingface.co/datasets/{REPO}/resolve/{REVISION}/{path}"


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        while block := f.read(CHUNK):
            h.update(block)
    return h.hexdigest()


def download(path: str, size: int, expected_sha: str) -> dict[str, object]:
    final = RAW_DIR / path
    part = final.with_name(final.name + ".part")
    final.parent.mkdir(parents=True, exist_ok=True)
    started = _utc_now()
    if final.exists():
        print(f"[skip-download] {path} exists; verifying hash", flush=True)
    else:
        for attempt in range(1, 31):
            have = part.stat().st_size if part.exists() else 0
            if have == size:
                break
            req = urllib.request.Request(_url(path), headers={"Range": f"bytes={have}-", "User-Agent": "dataset-audit/0.1"})
            try:
                with urllib.request.urlopen(req, timeout=60) as resp, part.open("ab") as out:
                    if have and resp.status != 206:
                        raise RuntimeError(f"server ignored Range (status {resp.status})")
                    last = time.monotonic()
                    while block := resp.read(CHUNK):
                        out.write(block)
                        have += len(block)
                        if time.monotonic() - last > 30:
                            print(f"[progress] {path} {have / size:.1%}", flush=True)
                            last = time.monotonic()
            except Exception as exc:  # transient network errors -> resume
                print(f"[retry {attempt}] {path}: {type(exc).__name__}: {exc}", flush=True)
                time.sleep(min(60, 2 ** min(attempt, 6)))
        if part.stat().st_size != size:
            raise RuntimeError(f"{path}: size {part.stat().st_size} != expected {size}")
        part.rename(final)
    actual = _sha256(final)
    if actual != expected_sha:
        raise RuntimeError(f"{path}: sha256 mismatch {actual} != {expected_sha}")
    os.chmod(final, stat.S_IREAD | stat.S_IRGRP | stat.S_IROTH)  # read-only raw input
    print(f"[verified] {path} sha256 ok", flush=True)
    return {"path": path, "url": _url(path), "bytes": size, "sha256": actual,
            "sha256_matches_hf_lfs_oid": True, "download_started_utc": started, "verified_utc": _utc_now()}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", nargs="*", default=list(FILES))
    args = ap.parse_args()
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8")) if MANIFEST.exists() else {
        "source_id": "fnspid", "snapshot_id": SNAPSHOT_ID, "repo": f"https://huggingface.co/datasets/{REPO}",
        "revision": REVISION, "licence_ref": "HF card: CC BY-NC 4.0 (see reports/LICENSING_REVIEW_REGISTER.md)",
        "files": []}
    done = {f["path"]: f for f in manifest["files"]}
    for path in args.only:
        size, sha = FILES[path]
        done[path] = download(path, size, sha)
        manifest["files"] = [done[p] for p in FILES if p in done]
        MANIFEST.parent.mkdir(parents=True, exist_ok=True)
        MANIFEST.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
