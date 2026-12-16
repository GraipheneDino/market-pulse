"""Fetch and cache SEC EDGAR entity types for candidate tickers (D-014 equity filter).

Uses https://www.sec.gov/files/company_tickers.json (current ticker -> CIK) and
https://data.sec.gov/submissions/CIK##########.json (entityType, sic). Generic User-Agent, <= 4 req/s.
Cache: data/raw/sec/entity_types.json (resumable; each entry records retrieval time and HTTP status).
Tickers absent from company_tickers.json are recorded as `not_in_edgar_current` (no request made).

Usage: .venv/Scripts/python -I scripts/phase2/sec_entity_types.py <tickers.txt>
"""

from __future__ import annotations

import json
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CACHE = ROOT / "data" / "raw" / "sec" / "entity_types.json"
TICKERS_FILE = ROOT / "data" / "raw" / "sec" / "company_tickers.json"
UA = {"User-Agent": "marketpulse-research-audit/0.1 (non-commercial research)"}


def _get(url: str) -> tuple[int, bytes]:
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30) as r:
            return r.status, r.read()
    except urllib.error.HTTPError as exc:
        return exc.code, b""


def main(path: str) -> int:
    wanted = sorted({t.strip().upper() for t in Path(path).read_text(encoding="utf-8").split() if t.strip()})
    if not TICKERS_FILE.exists():
        st, body = _get("https://www.sec.gov/files/company_tickers.json")
        if st != 200:
            raise SystemExit(f"company_tickers.json HTTP {st}")
        TICKERS_FILE.parent.mkdir(parents=True, exist_ok=True)
        TICKERS_FILE.write_bytes(body)
    ct = {v["ticker"].upper(): v for v in json.loads(TICKERS_FILE.read_text(encoding="utf-8")).values()}
    cache = json.loads(CACHE.read_text(encoding="utf-8")) if CACHE.exists() else {}
    fetched = 0
    for t in wanted:
        if t in cache:
            continue
        now = datetime.now(timezone.utc).isoformat(timespec="seconds")
        v = ct.get(t)
        if v is None:
            cache[t] = {"status": "not_in_edgar_current", "retrieved_utc": now}
            continue
        st, body = _get(f"https://data.sec.gov/submissions/CIK{int(v['cik_str']):010d}.json")
        rec = {"cik": int(v["cik_str"]), "edgar_title": v["title"], "http_status": st, "retrieved_utc": now}
        if st == 200:
            s = json.loads(body)
            rec.update(status="ok", entity_type=s.get("entityType"), sic=s.get("sic") or None,
                       sic_description=s.get("sicDescription") or None)
        else:
            rec["status"] = "http_error"
        cache[t] = rec
        fetched += 1
        if fetched % 50 == 0:
            CACHE.write_text(json.dumps(cache, indent=1, sort_keys=True), encoding="utf-8")
            print(f"fetched {fetched}", flush=True)
        time.sleep(0.25)
    CACHE.parent.mkdir(parents=True, exist_ok=True)
    CACHE.write_text(json.dumps(cache, indent=1, sort_keys=True), encoding="utf-8")
    errors = [t for t in wanted if cache[t]["status"] == "http_error"]
    print(json.dumps({"wanted": len(wanted), "fetched_now": fetched, "http_errors": errors[:20], "n_errors": len(errors)}))
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
