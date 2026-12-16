"""Massive free-tier smoke test for a small pilot universe.

If MARKETPULSE_MASSIVE_API_KEY is not set, writes a BLOCKED result and exits 0 (no fabricated calls).
Otherwise, at the Basic-plan pace (<=5 calls/min), it requests for each pilot ticker:
  daily aggregates (adjusted and unadjusted), splits, dividends, ticker overview, ticker events,
  historical news for two windows (with pagination), and validates OHLC + session alignment.

Outputs (no secrets, no article text beyond field-completeness counts):
  reports/phase1/massive_smoke_test.json       call log: redacted URL, status, request_id, timings, schema
  reports/phase1/massive_news_density.csv      articles per ticker-month and field completeness
  data/raw/massive/<run_id>/*.json              raw responses (gitignored) for reconciliation

Usage: .venv/Scripts/python -I scripts/phase1/massive_smoke_test.py
"""

from __future__ import annotations

import json
import sys
from collections import Counter, defaultdict
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from marketpulse.core.calendar import is_session  # noqa: E402
from marketpulse.providers.massive import ENV_KEY, CallRecord, MassiveClient, MissingCredentials  # noqa: E402

OUT = ROOT / "reports" / "phase1"
# Diversified pilot: mega-cap tech with recent splits, dividend payers (Phase 0 roster CAT, KO), a financial,
# an ETF benchmark. Windows chosen inside the Basic plan's documented 2-year history.
PILOT = ["AAPL", "NVDA", "KO", "CAT", "JPM", "SPY"]
AGG_WINDOW = ("2024-12-16", "2026-12-15")
NEWS_WINDOWS = [("2025-06-02T00:00:00Z", "2025-06-30T23:59:59Z"), ("2026-11-02T00:00:00Z", "2026-11-30T23:59:59Z")]
NEWS_FIELDS = ["id", "published_utc", "title", "description", "publisher", "tickers", "keywords", "insights",
               "article_url", "author"]


def _validate_aggs(results: list[dict[str, Any]]) -> dict[str, int]:
    c: Counter[str] = Counter()
    for r in results:
        c["bars"] += 1
        o, h, low, cl, v = (r.get(k) for k in ("o", "h", "l", "c", "v"))
        if None in (o, h, low, cl, v):
            c["null_field"] += 1
            continue
        d = datetime.fromtimestamp(r["t"] / 1000, tz=timezone.utc).date()  # Polygon-style ms epoch
        c["off_calendar"] += 0 if is_session(d) else 1
        c["nonpositive"] += int(min(o, h, low, cl) <= 0)
        c["high_lt_max_oc"] += int(h < max(o, cl))
        c["low_gt_min_oc"] += int(low > min(o, cl))
        c["high_lt_low"] += int(h < low)
    return dict(c)


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    run_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    try:
        client = MassiveClient()
    except MissingCredentials:
        res = {"run_id": run_id, "status": "BLOCKED", "reason": f"{ENV_KEY} not set; no API calls made",
               "pilot": PILOT, "reachability": "see provider_reachability.json (401 'API Key was not provided')"}
        (OUT / "massive_smoke_test.json").write_text(json.dumps(res, indent=2) + "\n", encoding="utf-8")
        print(json.dumps(res))
        return 0

    raw_dir = ROOT / "data" / "raw" / "massive" / run_id
    raw_dir.mkdir(parents=True, exist_ok=True)
    calls: list[dict[str, Any]] = []
    checks: dict[str, Any] = {}
    density: dict[tuple[str, str], Counter[str]] = defaultdict(Counter)

    def keep(rec: CallRecord) -> CallRecord:
        calls.append(rec.summary())
        (raw_dir / f"{len(calls):03d}_{rec.name.replace(':', '_')}.json").write_text(
            json.dumps(rec.body, indent=1), encoding="utf-8")
        return rec

    for t in PILOT:
        for adjusted in (False, True):
            rec = keep(client.daily_aggs(t, *AGG_WINDOW, adjusted=adjusted))
            if isinstance(rec.body, dict) and isinstance(rec.body.get("results"), list):
                checks[f"{t}:{'adj' if adjusted else 'raw'}"] = _validate_aggs(rec.body["results"])
        keep(client.splits(t))
        keep(client.dividends(t))
        keep(client.ticker_overview(t))
        keep(client.ticker_events(t))
        for gte, lte in NEWS_WINDOWS:
            rec = keep(client.news(t, gte, lte))
            pages = 1
            while True:
                body = rec.body if isinstance(rec.body, dict) else {}
                for a in body.get("results") or []:
                    month = str(a.get("published_utc", ""))[:7]
                    c = density[(t, month)]
                    c["articles"] += 1
                    for f in NEWS_FIELDS:
                        v = a.get(f)
                        c[f"has_{f}"] += int(v not in (None, "", [], {}))
                nxt = body.get("next_url")
                if not nxt or pages >= 5:  # cap pagination in the smoke test
                    checks[f"{t}:news:{gte[:7]}:pages"] = pages
                    checks[f"{t}:news:{gte[:7]}:truncated_at_cap"] = bool(nxt)
                    break
                rec = keep(client.follow(f"news:{t}:page{pages + 1}", nxt))
                pages += 1

    rows = [{"ticker": t, "month": m, **dict(c)} for (t, m), c in sorted(density.items())]
    if rows:
        cols = sorted({k for r in rows for k in r})
        lines = [",".join(cols)] + [",".join(str(r.get(k, 0)) for k in cols) for r in rows]
        (OUT / "massive_news_density.csv").write_text("\n".join(lines) + "\n", encoding="utf-8")
    statuses = Counter(str(c.get("http_status")) for c in calls)
    res = {"run_id": run_id, "status": "COMPLETED" if statuses.get("200") == len(calls) else "PARTIAL",
           "pilot": PILOT, "agg_window": AGG_WINDOW, "news_windows": NEWS_WINDOWS,
           "http_status_counts": dict(statuses), "ohlc_checks": checks, "calls": calls,
           "raw_dir": str(raw_dir.relative_to(ROOT))}
    (OUT / "massive_smoke_test.json").write_text(json.dumps(res, indent=2, default=str) + "\n", encoding="utf-8")
    print(json.dumps({k: res[k] for k in ("run_id", "status", "http_status_counts")}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
