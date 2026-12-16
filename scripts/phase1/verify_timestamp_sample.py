"""Small, deterministic external verification of FNSPID timestamps against publisher page metadata.

For a seeded sample of URLs from one staged file/host, fetch the public page (polite delay, one
attempt each), extract the page's declared publication time (meta article:published_time,
JSON-LD datePublished, or <time datetime>), and compare with FNSPID's raw Date.

Outputs reports/phase1/timestamp_verification_<label>.csv (url, fnspid raw, page time, offsets).
No article text is stored. A blocked/failed fetch is recorded as such, never guessed.

Usage: .venv/Scripts/python -I scripts/phase1/verify_timestamp_sample.py All_external benzinga.com clock_time 12
"""

from __future__ import annotations

import csv
import re
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

import polars as pl

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from marketpulse.audit.timestamps import classify_expr  # noqa: E402

STAGED = ROOT / "data" / "staged" / "fnspid_news" / "hf-bf9189c41527"
OUT = ROOT / "reports" / "phase1"
PATTERNS = [
    re.compile(r'<meta[^>]+property=["\']article:published_time["\'][^>]+content=["\']([^"\']+)', re.I),
    re.compile(r'<meta[^>]+content=["\']([^"\']+)["\'][^>]+property=["\']article:published_time', re.I),
    re.compile(r'"datePublished"\s*:\s*"([^"]+)"', re.I),
    re.compile(r'<time[^>]+datetime=["\']([^"\']+)', re.I),
]


def page_time(html: str) -> tuple[str | None, str | None]:
    for i, p in enumerate(PATTERNS):
        m = p.search(html)
        if m:
            return m.group(1), ["og_published_time", "og_published_time", "jsonld_datePublished", "time_tag"][i]
    return None, None


def parse_any(s: str) -> datetime | None:
    s = s.strip().replace("Z", "+00:00")
    for fmt in (None, "%Y-%m-%dT%H:%M:%S%z", "%Y-%m-%d %H:%M:%S%z"):
        try:
            d = datetime.fromisoformat(s) if fmt is None else datetime.strptime(s, fmt)
            return d if d.tzinfo else None  # naive page times are not comparable
        except ValueError:
            continue
    return None


def main(file: str, host: str, ts_class: str, n: int) -> int:
    lf = pl.scan_parquet(str(STAGED / file / "part-*.parquet")).with_columns(cls=classify_expr())
    pool = (lf.filter((pl.col("cls") == ts_class) & pl.col("url").str.contains(host, literal=True))
            .select("raw_date", "url", "symbol").collect(engine="streaming"))
    sample = pool.sample(n=min(n, pool.height), seed=20261216, shuffle=True)
    rows = []
    for raw, url, sym in sample.iter_rows():
        rec = {"url": url, "symbol": sym, "fnspid_raw_date": raw, "page_time": None, "page_time_source": None,
               "http_status": None, "error": None, "offset_minutes_page_minus_fnspid_as_utc": None}
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (research timestamp audit)"})
            with urllib.request.urlopen(req, timeout=20) as r:
                rec["http_status"] = r.status
                html = r.read(400_000).decode("utf-8", "replace")
            pt, src = page_time(html)
            rec["page_time"], rec["page_time_source"] = pt, src
            if pt and (d := parse_any(pt)):
                f = datetime.strptime(raw, "%Y-%m-%d %H:%M:%S UTC").replace(tzinfo=timezone.utc)
                rec["offset_minutes_page_minus_fnspid_as_utc"] = round((d - f).total_seconds() / 60, 1)
        except urllib.error.HTTPError as e:
            rec["http_status"], rec["error"] = e.code, "http_error"
        except Exception as e:  # recorded, not hidden
            rec["error"] = f"{type(e).__name__}: {str(e)[:120]}"
        rows.append(rec)
        print(rec["http_status"], rec["page_time_source"], rec["offset_minutes_page_minus_fnspid_as_utc"], flush=True)
        time.sleep(3)
    out = OUT / f"timestamp_verification_{file}_{host.replace('.', '_')}_{ts_class}.csv"
    with out.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4])))
